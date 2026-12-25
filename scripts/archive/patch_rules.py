from pathlib import Path

p = Path("src/agents/verifier.py")
t = p.read_text(encoding="utf-8")
old = "    return res\n\n\ndef verify(pid):"
assert t.count(old) == 1, "point d'insertion introuvable ou multiple"

NEW = r'''    pt = facts["patient"]
    syms = ["EGFR", "KRAS", "TP53", "STK11", "KEAP1", "BRAF", "NF1", "RB1",
            "SMARCA4", "RBM10", "MET", "ERBB2", "PIK3CA"]
    mine = {m["gene"] for m in facts["mutations"]}
    cited = [g for g in syms if re.search(rf"\b{g}\b", body)]
    wrong_genes = [g for g in cited if g not in mine]
    res.append({"check": "mutations", "cited": cited, "not_in_record": wrong_genes, "ok": not wrong_genes})

    vs = (pt.get("vital_status") or "").lower()
    alive = re.search(r"\b(vivante?|en vie|alive|living)\b", body, re.I)
    dead = re.search(r"\b(d[\u00e9e]c[\u00e9e]d[\u00e9e]e?s?|morte?|dead|deceased)\b", body, re.I)
    bad_vs = (vs == "dead" and alive) or (vs == "alive" and dead)
    res.append({"check": "statut_vital", "expected": vs, "ok": not bad_vs})

    allowed = {int(v) for v in (pt.get("days_to_death"), pt.get("days_to_last_follow_up")) if v is not None}
    nums = [int(re.sub(r"\D", "", x)) for x in
            re.findall(r"(\d{1,3}(?:[\s\u202f\u00a0]\d{3})+|\d+)(?:[.,]\d+)?\s*jours", body)]
    res.append({"check": "jours", "allowed": sorted(allowed), "found": nums,
                "ok": all(n in allowed for n in nums)})
'''
t = t.replace(old, NEW + old)
p.write_text(t, encoding="utf-8")
print("ok: 3 regles ajoutees")
