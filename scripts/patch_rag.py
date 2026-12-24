import re
from pathlib import Path

p = Path("src/agents/verifier.py")
t = p.read_text(encoding="utf-8")

assert t.count("def verify(pid):") == 1, "def verify introuvable ou multiple"
new_funcs = '''JUDGE_NOTE = "NOTE: le compte rendu IU est attache a ce dossier mais provient d'un AUTRE patient (dossier composite).\\n"


def build_judge_input(facts, claims, rag):
    if not rag:
        return JUDGE_NOTE + f"FAITS:\\n{facts}\\n\\nAFFIRMATIONS:\\n{json.dumps(claims, ensure_ascii=False)}"
    from src.agents.rag import retrieve
    items = [{"claim": c["claim"], "faits_pertinents": retrieve(facts, c["claim"])} for c in claims]
    return (JUDGE_NOTE + "Pour chaque affirmation, seuls les faits les plus pertinents (retrouves par similarite) sont fournis. "
            "Si ces faits ne permettent pas de conclure, reponds unverifiable.\\n" + json.dumps(items, ensure_ascii=False))


def judge_claims(facts, claims, rag=None):
    if rag is None:
        rag = os.getenv("VERIFIER_RAG", "0") == "1"
    return ask_json(JUDGE, build_judge_input(facts, claims, rag))


'''
t = t.replace("def verify(pid):", new_funcs + "def verify(pid):")

t, n = re.subn(r"^    verdicts = ask_json\(JUDGE,.*$", "    verdicts = judge_claims(facts, claims)", t, flags=re.M)
assert n == 1, f"ligne verdicts introuvable ({n})"
p.write_text(t, encoding="utf-8")
print("ok")
