from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AI Internship Finder"
    APP_VERSION: str = "0.2.0"

    # MongoDB (matches .env keys)
    MONGO_URI: str
    MONGO_DB_NAME: str = "internship_finder"

    # JWT Auth (matches .env keys)
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Semantic Search / Embeddings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    SEARCH_DEFAULT_LIMIT: int = 10
    SEARCH_MAX_LIMIT: int = 50

    # Agentic AI Copilot (optional LLM for Coach & Explanation narrative polish)
    # Falls back cleanly to offline grounded-deterministic mode if key is missing.
    LLM_PROVIDER: str = "groq"  # "groq" | "gemini" | "ollama" | "none"
    GROQ_API_KEY: str | None = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-2.0-flash"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    AGENT_MAX_SEARCH_ATTEMPTS: int = 3

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
