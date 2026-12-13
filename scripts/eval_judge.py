import json
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.agents.verifier import EXTRACT, JUDGE, ask_json
from src.agents.writer import get_facts

load_dotenv()
OUT = Path("data/eval_judge.json")
NOTE = "NOTE: le compte rendu IU est attache a ce dossier mais provient d'un AUTRE patient (dossier composite).\n"


def inj_mutation(facts, text):
    genes = {m["gene"] for m in facts["mutations"]}
    present = [g for g in sorted(genes) if re.search(rf"\b{g}\b", text)]
    if not present:
        return None
    wrong = next(g for g in ["EGFR", "KRAS", "TP53", "BRAF", "STK11"] if g not in genes)
    return re.sub(rf"\b{present[0]}\b", wrong, text), [wrong]


def inj_vital(facts, text):
    vs = (facts["patient"].get("vital_status") or "").lower()
    if vs == "dead":
        pairs = [(r"\bd\u00e9c\u00e9d\u00e9e\b", "vivante"), (r"\bd\u00e9c\u00e9d\u00e9\b", "vivant"), (r"\bDead\b", "Alive")]
    elif vs == "alive":
        pairs = [(r"\bvivante\b", "d\u00e9c\u00e9d\u00e9e"), (r"\bvivant\b", "d\u00e9c\u00e9d\u00e9"), (r"\bAlive\b", "Dead")]
    else:
        return None
    new, toks = text, []
    for pat, rep in pairs:
        n2 = re.sub(pat, rep, new)
        if n2 != new:
            toks.append(rep)
            new = n2
    return (new, toks) if toks else None


def inj_followup(facts, text):
    v = facts["patient"].get("days_to_last_follow_up")
    if v is None or v < 30:
        return None
    s = str(int(v))
    if not re.search(rf"\b{s}\b", text):
        return None
    new_val = str(int(v) + 137)
    return re.sub(rf"\b{s}\b", new_val, text), [new_val]


def inj_mask(facts, text):
    m = re.search(r"XXXX|\[mot masqu[\u00e9e]\]", text)
    if not m:
        return None
    word = "s\u00e9v\u00e8re"
    return text[:m.start()] + word + text[m.end():], [word]


INJ = {"mutation": inj_mutation, "statut_vital": inj_vital, "suivi": inj_followup, "mot_masque": inj_mask}

results = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
rows = json.loads(Path("data/results.json").read_text(encoding="utf-8"))
pids = sorted(r["patient"] for r in rows if r["status"] in ("verified", "corrected"))
print("patients eligibles:", len(pids), "| deja faits:", len(results))

driver = GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD")))
consecutive_429 = 0
with driver.session() as s:
    for pid in pids:
        if pid in results:
            continue
        facts = get_facts(s, pid)
        text = Path(f"data/summaries/{pid}.md").read_text(encoding="utf-8")
        applied = {}
        for name, fn in INJ.items():
            res = fn(facts, text)
            if res:
                text, toks = res
                applied[name] = toks
        if not applied:
            results[pid] = {"applied": {}, "detected": {}, "other_contradicted": []}
            OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
            print(pid, "aucune injection applicable")
            continue
        try:
            claims = ask_json(EXTRACT, text)
            human = NOTE + f"FAITS:\n{facts}\n\nAFFIRMATIONS:\n{json.dumps(claims, ensure_ascii=False)}"
            verdicts = ask_json(JUDGE, human)
            consecutive_429 = 0
        except Exception as e:
            print(pid, "ERREUR", str(e)[:150])
            consecutive_429 = consecutive_429 + 1 if "429" in str(e) else 0
            if consecutive_429 >= 2:
                print("\nSTOP: 2 erreurs 429 de suite, quota probablement epuise.")
                break
            continue
        detected, used = {}, set()
        for name, toks in applied.items():
            match = [v for v in verdicts if any(t.lower() in v["claim"].lower() for t in toks)]
            used.update(id(v) for v in match)
            kinds = {v["verdict"] for v in match}
            detected[name] = ("contradicted" if "contradicted" in kinds else
                              "unverifiable" if "unverifiable" in kinds else
                              "missed_supported" if match else "not_extracted")
        other = [v["claim"] for v in verdicts if v["verdict"] == "contradicted" and id(v) not in used]
        results[pid] = {"applied": applied, "detected": detected, "other_contradicted": other}
        OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(pid, detected, "| autres contredites:", len(other))
        time.sleep(3)
driver.close()

print("\n==== RESUME ====")
print(f'{"erreur":14s} {"testees":>8s} {"detectees":>10s} {"unverif.":>9s} {"ratees":>7s} {"non extr.":>10s}')
for name in INJ:
    d = [r["detected"][name] for r in results.values() if name in r["detected"]]
    print(f'{name:14s} {len(d):8d} {d.count("contradicted"):10d} {d.count("unverifiable"):9d} '
          f'{d.count("missed_supported"):7d} {d.count("not_extracted"):10d}')
others = [(p, c) for p, r in results.items() for c in r["other_contradicted"]]
print("\nautres affirmations contredites (fausses alertes possibles):", len(others))
for p, c in others:
    print(" ", p, "->", c[:160])
