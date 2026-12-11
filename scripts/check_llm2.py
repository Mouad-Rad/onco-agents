from src.llm import get_llm
from src.llm_utils import invoke_retry

print(invoke_retry(get_llm(), [("human", "Reponds uniquement par: OK")]))
