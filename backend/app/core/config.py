from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Pyxon AI Document Parser"
    api_prefix: str = "/api"

    # Storage
    data_dir: str = Field(default="./data")
    uploads_dir: str = Field(default="./data/uploads")
    sqlite_path: str = Field(default="./data/app.db")
    chroma_dir: str = Field(default="./data/chroma")

    # Limits
    max_upload_mb: int = 10

    # Retrieval
    embedder: str = Field(default="hashing")  # hashing | sentence_transformers
    st_model_name: str = Field(default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    vector_top_k: int = 8
    hybrid_alpha: float = 0.65  # weight for vector score in hybrid

    # CORS
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"])


settings = Settings()
