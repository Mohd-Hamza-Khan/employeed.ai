from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    openai_api_key: str
    database_url: str = "postgresql+psycopg://employeed:employeed@db:5432/employeed"
    use_external_pooler: bool = False  # Set True on paid Render Postgres with PgBouncer
    cors_origins: str = "http://localhost:3000"
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_rewrite_attempts: int = 3
    target_ats_score: int = 85

    # Tiered model routing
    model_fast: str = "gpt-4o-mini"
    model_balanced: str = "gpt-4o-mini"
    model_reasoning: str = "gpt-4o"

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def psycopg_conninfo(self) -> str:
        """Plain libpq URI for langgraph-checkpoint-postgres."""
        url = self.sqlalchemy_database_url
        return url.replace("postgresql+psycopg://", "postgresql://", 1)

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
