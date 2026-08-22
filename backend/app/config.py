from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESEARCH_DEPTH = {
    "quick": {"queries_per_source": 3, "results_per_query": 8, "max_raw_signals": 40},
    "standard": {"queries_per_source": 5, "results_per_query": 12, "max_raw_signals": 75},
    "deep": {"queries_per_source": 8, "results_per_query": 15, "max_raw_signals": 120},
}
SOURCE_RELIABILITY = {"google_trends": 1.0, "youtube": .9, "google_shopping": .9, "public_web": .6}

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite+aiosqlite:///./aura.db"
    llm_model: str = ""
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    serpapi_api_key: str = ""
    youtube_api_key: str = ""
    http_timeout_seconds: float = 15
    http_max_retries: int = 3
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    cluster_distance_threshold: float = .35
    min_cluster_signals: int = 3
    min_corroborating_source_types: int = 2
    creative_max_source_similarity: float = .88
    cors_origins: str = "http://localhost:8000"

@lru_cache
def get_settings() -> Settings:
    return Settings()
