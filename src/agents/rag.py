import re

import numpy as np
from fastembed import TextEmbedding

_model = None
_cache = {}
COMPOSITE = "Le compte rendu radiologique IU provient d'un autre patient (dossier composite) et ne decrit pas ce patient."


def model():
    global _model
    if _model is None:
        _model = TextEmbedding("BAAI/bge-small-en-v1.5")
    return _model


def fact_sentences(f):
    p, d = f["patient"], f["diagnostic"]
    S = [
        f"Patient {p.get('id')}: sexe (sex) {p.get('sex')}, age au diagnostic (age) {p.get('age')} ans, annee du diagnostic (year) {p.get('year')}",
        f"Statut vital (vital status): {p.get('vital_status')}; delai de deces (days to death): {p.get('days_to_death')} jours; "
        f"delai de suivi (days to last follow-up): {p.get('days_to_last_follow_up')} jours; reponse a la maladie (disease response): {p.get('disease_response')}",
        f"Tabagisme (smoking): {p.get('smoking')}",
        f"Diagnostic: {f['type']} ({d.get('detail')}), code ICD-10 {d.get('icd10')}, site de la tumeur (tumor site) {d.get('site')}, lateralite (laterality) {d.get('laterality')}",
        f"Stade (stage): {d.get('stage')}, groupe de stade (stage group) {d.get('stage_group')}; classification TNM: {d.get('t')} {d.get('n')} {d.get('m')}; residu (residual disease) {d.get('residual')}",
    ]
    for m in f["mutations"]:
        S.append(f"Mutation (biologie, biology): gene {m['gene']}, variante {m['variant']}, consequence {m['consequence']}")
    if not f["mutations"]:
        S.append("Mutation (biologie, biology): aucune mutation trouvee dans les 13 genes suivis")
    for im in f["imagerie"]:
        S.append(f"Imagerie TCIA (imaging): modalites {im['modalites']}, {im['series']} series, {im['images']} images")
    S.append(COMPOSITE)
    for r in f["rapports"]:
        for part in re.split(r"(?<=[.!?])\s+|\n", r["texte"]):
            part = part.strip()
            if len(part) > 15:
                S.append(f"Compte rendu IU ({r['id']}): {part}")
        for t in r["trouvailles"]:
            S.append(f"Compte rendu IU, terme: {t['finding']} {t['location']} {t['side'] or ''}".strip())
    return S


def _index(f):
    S = fact_sentences(f)
    key = hash(tuple(S))
    if key not in _cache:
        V = np.array(list(model().embed(S)), dtype="float32")
        V /= np.linalg.norm(V, axis=1, keepdims=True)
        _cache[key] = (S, V)
    return _cache[key]


def retrieve(f, claim, k=6):
    S, V = _index(f)
    q = np.array(list(model().embed([claim])), dtype="float32")[0]
    q /= np.linalg.norm(q)
    got = [S[i] for i in (V @ q).argsort()[::-1][:k]]
    if COMPOSITE not in got:
        got.append(COMPOSITE)
    return got
