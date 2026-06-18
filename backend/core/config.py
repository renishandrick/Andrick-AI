import os

class Settings:
    PROJECT_NAME: str = "Andrick AI"
    VECTOR_STORE_PATH: str = os.path.join("data", "vectorstore")
    DB_PATH: str = os.path.join("data", "db", "andrick.db")
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "qwen2.5:3b" # Adjusted for 4GB VRAM
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"

settings = Settings()
