import os

from dotenv import load_dotenv

load_dotenv()


def get_llm(temperature=0):
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL"), temperature=temperature)
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL"), temperature=temperature)
