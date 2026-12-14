from functools import lru_cache
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "CommerceOps AI"
    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"),
    )
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000"
    frontend_url: str = "http://localhost:3000"

    database_url: str = ""
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    gemini_api_key: str = ""
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_embedding_dimension: int = 3072
    gemini_generation_model: str = "gemini-4-hydrogen"

    # RAG & Knowledge Base settings
    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.65
    rag_max_context_chunks: int = 5
    rag_max_context_characters: int = 6000
    max_knowledge_file_size_mb: int = 10

    # Storage Provider settings (Cloud S3/R2 compatible or local dev fallback)
    storage_provider: str = "local"
    storage_local_dir: str = "storage_uploads"
    s3_endpoint_url: str = ""
    s3_bucket: str = ""
    s3_region: str = "auto"
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def env_name(self) -> str:
        return self.app_env

    @property
    def cors_origin_list(self) -> list[str]:
        origins = {o.strip() for o in self.cors_origins.split(",") if o.strip()}
        if self.frontend_url.strip():
            origins.add(self.frontend_url.strip())
        return sorted(origins)

    def require_jwt_secret(self) -> str:
        if not self.jwt_secret_key or len(self.jwt_secret_key) < 16:
            raise RuntimeError("JWT_SECRET_KEY must be configured with at least 16 characters.")
        return self.jwt_secret_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
