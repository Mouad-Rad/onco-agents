import json
import re
import time


def text_of(content):
    if isinstance(content, str):
        return content
    return "".join(x if isinstance(x, str) else x.get("text", "") for x in content)


def invoke_retry(llm, messages, tries=5):
    wait = 20
    for i in range(tries):
        try:
            return text_of(llm.invoke(messages).content)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(wait)
            wait = min(wait * 2, 120)


def clean_json(text):
    return re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', text)


def ask_json_retry(llm, system, human, tries=4):
    last = None
    for i in range(tries):
        out = invoke_retry(llm, [("system", system), ("human", human)])
        m = re.search(r"\[.*\]", out, re.S)
        if m:
            try:
                return json.loads(clean_json(m.group(0)))
            except json.JSONDecodeError as e:
                last = e
    raise ValueError(f"JSON illisible apres {tries} essais: {last}")
