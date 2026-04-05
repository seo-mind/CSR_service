from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "SR 운영 관리 시스템"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql://sradmin:srpassword@localhost:5432/sr_management"

    # JWT
    JWT_SECRET_KEY: str = "sr-management-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"
    OLLAMA_LLM_MODEL: str = "EEVE-Korean-10.8B:latest"
    EMBEDDING_DIMENSION: int = 768

    # File Upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB

    # RAG
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100
    MIN_SIMILARITY: float = 0.5

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
