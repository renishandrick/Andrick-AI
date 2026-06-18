from langchain_ollama import ChatOllama
from backend.core.config import settings

def get_llm():
    """
    Returns the configured Ollama LLM instance.
    Make sure Ollama is running locally with the specified model pulled.
    """
    llm = ChatOllama(
        base_url=settings.OLLAMA_BASE_URL,
        model=settings.LLM_MODEL,
        temperature=0.2
    )
    return llm
