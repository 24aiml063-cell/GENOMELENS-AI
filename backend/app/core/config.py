"""
GenomeLens AI — Central backend configuration via environment variables.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    # Database
    DATABASE_URL: str = "postgresql://genomelens:genomelens@localhost:5432/genomelens_db"

    # DNABERT-2
    DNABERT_MODEL_NAME: str = "zhihan1996/DNABERT-2-117M"
    MODEL_DIR: str = "./models"
    DEVICE: str = "auto"  # "auto" | "cpu" | "cuda"

    # FAISS
    FAISS_INDEX_PATH: str = "./faiss/index/index.faiss"
    FAISS_METADATA_PATH: str = "./faiss/metadata/metadata.json"
    TOP_K: int = 5

    # Limits
    MAX_SEQUENCE_LENGTH: int = 10000

    # CORS
    CORS_ORIGINS: str = "http://localhost:8501"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


# Singleton — import this everywhere
settings = Settings()
