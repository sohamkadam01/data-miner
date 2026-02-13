from pydantic_settings import BaseSettings
from pydantic import computed_field
from typing import Optional, List
from enum import Enum


class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"


class Settings(BaseSettings):
    # ==============================
    # Application
    # ==============================
    APP_NAME: str = "Knowledge System"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"  # development | production


    # ==============================
    # Database - PostgreSQL
    # ==============================
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "ai_data_miner"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "soham"

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        """Sync SQLAlchemy connection string"""
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/"
            f"{self.POSTGRES_DB}"
        )

    @computed_field
    @property
    def ASYNC_DATABASE_URL(self) -> str:
        """Async SQLAlchemy connection string"""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/"
            f"{self.POSTGRES_DB}"
        )


    # ==============================
    # Neo4j
    # ==============================
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"


    # ==============================
    # Redis
    # ==============================
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0


    # ==============================
    # Vector Store
    # ==============================
    VECTOR_DIMENSION: int = 384
    SIMILARITY_THRESHOLD: float = 0.7
    FAISS_INDEX_PATH: str = "data/faiss.index"


    # ==============================
    # Embeddings
    # ==============================
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"


    # ==============================
    # Web Search APIs
    # ==============================
    SERPAPI_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    GOOGLE_CX_ID: Optional[str] = None


    # ==============================
    # RSS Feeds
    # ==============================
    RSS_FEEDS: List[str] = [
        "http://feeds.bbci.co.uk/news/rss.xml",
        "https://www.nasa.gov/rss/dyn/breaking_news.rss",
        "https://news.ycombinator.com/rss",
        "https://arxiv.org/rss/cs.AI"
    ]


    # ==============================
    # LLM Settings
    # ==============================
    LLM_PROVIDER: LLMProvider = LLMProvider.LOCAL
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    LOCAL_MODEL_PATH: Optional[str] = None
    LLM_TEMPERATURE: float = 0.3
    MAX_TOKENS: int = 2048


    # ==============================
    # Scheduler
    # ==============================
    REFRESH_INTERVAL_HOURS: int = 6
    MAX_DOCUMENTS_PER_SOURCE: int = 100


    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
