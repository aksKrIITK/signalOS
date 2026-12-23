from typing import List, Optional
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "SignalOS"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 1800

    # Security & Auth
    SECRET_KEY: str = "signalos-super-secret-production-jwt-key-2026-secure"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Database & pgvector
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "signalos"
    DATABASE_URL: Optional[str] = None

    @field_validator("DATABASE_URL", mode="before")
    def assemble_db_connection(cls, v: Optional[str], info) -> str:
        if isinstance(v, str) and v:
            return v
        data = info.data
        return (
            f"postgresql+asyncpg://{data.get('POSTGRES_USER', 'postgres')}:"
            f"{data.get('POSTGRES_PASSWORD', 'postgres')}@"
            f"{data.get('POSTGRES_SERVER', 'localhost')}:"
            f"{data.get('POSTGRES_PORT', 5432)}/"
            f"{data.get('POSTGRES_DB', 'signalos')}"
        )

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_URL: Optional[str] = None

    @field_validator("REDIS_URL", mode="before")
    def assemble_redis_connection(cls, v: Optional[str], info) -> str:
        if isinstance(v, str) and v:
            return v
        data = info.data
        pwd = f":{data.get('REDIS_PASSWORD')}@" if data.get("REDIS_PASSWORD") else ""
        return f"redis://{pwd}{data.get('REDIS_HOST', 'localhost')}:{data.get('REDIS_PORT', 6379)}/0"

    # LLM API Keys
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    COHERE_API_KEY: Optional[str] = None

    DEFAULT_LLM_PROVIDER: str = "openai"
    DEFAULT_FAST_MODEL: str = "gpt-4o-mini"
    DEFAULT_REASONING_MODEL: str = "gpt-4o"
    DEFAULT_EMBEDDING_MODEL: str = "text-embedding-3-small"
    DEFAULT_RERANK_MODEL: str = "rerank-english-v3.0"

    # Agent Loop Guardrails
    MAX_AGENT_STEPS: int = 15
    MAX_TOOL_CALLS: int = 30
    MAX_RUNTIME_SECONDS: int = 180
    MAX_COST_USD: float = 0.50

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE_USER: int = 100
    RATE_LIMIT_PER_MINUTE_ORG: int = 1000

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
    ]

    # Message Queue & Kafka Architecture
    QUEUE_BACKEND: str = "redis"  # "kafka", "redis", "memory"
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_CONSUMER_GROUP: str = "signalos-workers"
    KAFKA_CLIENT_ID: str = "signalos-producer"
    KAFKA_AUTO_OFFSET_RESET: str = "earliest"

    # Distributed Retry & DLQ Configuration
    MAX_JOB_RETRIES: int = 3
    RETRY_INITIAL_DELAY_SECONDS: float = 1.0
    RETRY_MAX_DELAY_SECONDS: float = 60.0
    RETRY_BACKOFF_FACTOR: float = 2.0
    RETRY_JITTER: bool = True
    DLQ_ENABLED: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
