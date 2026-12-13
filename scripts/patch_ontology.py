from pathlib import Path


def patch(path, pairs):
    p = Path(path)
    t = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert t.count(old) == 1, f"{path}: motif introuvable ou multiple: {old[:70]!r}"
        t = t.replace(old, new)
    p.write_text(t, encoding="utf-8")
    print("ok", path)


patch("src/agents/normalizer.py", [
    ("from src.schema import PatientCase",
     '''from src.agents.ontology import lookup
from src.schema import PatientCase

EXCLUDE_FINDINGS = {"density", "opacity"}


def add_code(f):
    h = None if f["finding"].lower() in EXCLUDE_FINDINGS else lookup(f["finding"])
    f["onto_id"] = h["id"] if h else None
    return f


def diagnosis_code(raw, general):
    h = lookup(raw) if raw else None
    if h:
        return {"id": h["id"], "label": h["label"], "match": "exact"}
    if general == "Lung adenocarcinoma":
        g = lookup("Lung adenocarcinoma")
        if g:
            return {"id": g["id"], "label": g["label"], "match": "projet"}
    return None'''),
    ("            if m:\n                mutations.append(m)",
     '''            if m:
                h = lookup(m["gene"], f"{m['gene']} Gene")
                m["onto_id"] = h["id"] if h else None
                mutations.append(m)'''),
    ('"mesh": [x for x in (parse_mesh(t) for t in r.mesh_terms) if x],',
     '"mesh": [add_code(x) for x in (parse_mesh(t) for t in r.mesh_terms) if x],'),
    ('"diagnosis": norm_diagnosis(c.primary_diagnosis), "dx_detail": c.primary_diagnosis,',
     '"diagnosis": norm_diagnosis(c.primary_diagnosis), "dx_detail": c.primary_diagnosis,\n'
     '        "dx_onto": diagnosis_code(c.primary_diagnosis, norm_diagnosis(c.primary_diagnosis)),'),
])

patch("src/agents/kg_loader.py", [
    ('res=p["residual"], detail=p["dx_detail"],',
     'res=p["residual"], detail=p["dx_detail"],\n'
     '        dxid=(p["dx_onto"] or {}).get("id"), dxmatch=(p["dx_onto"] or {}).get("match"),'),
    ("residual: $res, detail: $detail}]->(d)",
     "residual: $res, detail: $detail, onto_id: $dxid, onto_match: $dxmatch}]->(d)"),
    ("MERGE (g:Gene {symbol: $gene})",
     "MERGE (g:Gene {symbol: $gene})\n            SET g.ncit = $gcode"),
    ('id=p["id"], gene=m["gene"], mid=f\'{p["id"]}-{m["gene"]}-{m["variant"]}\',',
     'id=p["id"], gene=m["gene"], gcode=m.get("onto_id"), mid=f\'{p["id"]}-{m["gene"]}-{m["variant"]}\','),
    ("MERGE (fi:Finding {name: $name})",
     "MERGE (fi:Finding {name: $name})\n                SET fi.ncit = $fcode"),
    ('rid=r["id"], name=f["finding"], loc=f["location"], side=f["side"],',
     'rid=r["id"], name=f["finding"], fcode=f.get("onto_id"), loc=f["location"], side=f["side"],'),
])
