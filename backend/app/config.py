"""
Application configuration using Pydantic BaseSettings.
Reads from environment variables with validation.
"""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    app_name: str = "Think Tank Intelligence Platform"
    app_version: str = "1.0.0"
    debug: bool = False
    environment: str = "development"
    frontend_url: str = "http://localhost:3000"
    trusted_proxy_ips: list[str] = []
    ai_enabled: bool = False
    ai_max_output_tokens: int = 8192
    ai_max_call_usd: float = 2.0
    stripe_enabled: bool = False
    pdf_resource_hosts: list[str] = []

    # Database
    database_url: str
    database_pool_size: int = 20
    database_max_overflow: int = 40

    # Redis
    redis_url: str

    # Security
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # OAuth
    google_client_id: Optional[str] = None
    google_client_secret: Optional[str] = None
    google_redirect_uri: Optional[str] = None

    # AI Services
    openai_api_key: str
    openai_api_base: Optional[str] = None  # For OpenRouter: https://openrouter.ai/api/v1
    anthropic_api_key: Optional[str] = None

    # AI Model Configuration
    translation_model_primary: str = "gpt-4o"
    translation_model_fallback: str = "claude-3-5-sonnet-20241022"
    translation_model_budget: str = "gpt-4o-mini"

    # AI Cost Management
    ai_budget_warning_usd: float = 500.0
    ai_budget_critical_usd: float = 800.0
    ai_budget_hard_limit_usd: float = 1000.0

    # Stripe
    stripe_secret_key: str
    stripe_webhook_secret: str
    stripe_price_id_pro: Optional[str] = None
    stripe_price_id_enterprise: Optional[str] = None

    # Email
    resend_api_key: Optional[str] = None
    email_from: str = "noreply@thinktank.com"

    # Telegram
    telegram_bot_token: Optional[str] = None

    # MinIO (S3-compatible storage)
    minio_endpoint: str = "localhost:9000"
    minio_public_endpoint: Optional[str] = None  # Browser-accessible endpoint for presigned URLs
    minio_access_key: str
    minio_secret_key: str
    minio_bucket: str = "thinktank"
    minio_secure: bool = False

    # Elasticsearch (optional)
    elasticsearch_url: Optional[str] = None

    # Monitoring
    sentry_dsn: Optional[str] = None

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"]

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # Available translation models (for user selection via OpenRouter)
    available_translation_models: list[dict] = [
        {"id": "google/gemini-2.5-flash-lite", "name": "Gemini 2.5 Flash Lite", "free": True},
        {"id": "google/gemini-2.5-flash", "name": "Gemini 2.5 Flash", "free": False},
        {"id": "google/gemini-2.0-flash-001", "name": "Gemini 2.0 Flash", "free": False},
        {"id": "anthropic/claude-3.5-sonnet", "name": "Claude 3.5 Sonnet", "free": False},
        {"id": "openai/gpt-4o-mini", "name": "GPT-4o Mini", "free": False},
        {"id": "openai/gpt-4o", "name": "GPT-4o", "free": False},
    ]

    # Crawler Settings
    crawler_delay_min: int = 2
    crawler_delay_max: int = 5
    crawler_max_retries: int = 3
    crawler_timeout_seconds: int = 30

    # Celery
    celery_broker_url: Optional[str] = None
    celery_result_backend: Optional[str] = None

    @model_validator(mode='after')
    def production_controls(self):
        if self.ai_max_call_usd < 0 or self.ai_budget_hard_limit_usd < 0 or not 256 <= self.ai_max_output_tokens <= 16384:
            raise ValueError('AI limits must be nonnegative and output tokens between 256 and 16384')
        if self.environment == 'production':
            if self.debug or len(self.jwt_secret_key.strip()) < 32 or self.jwt_secret_key == "your-super-secret-256-bit-key-change-this-in-production":
                raise ValueError('Production requires DEBUG=false and a strong JWT secret')
            if not self.frontend_url.startswith('https://') or '*' in self.cors_origins:
                raise ValueError('Production requires an HTTPS frontend and explicit CORS origins')
            if self.minio_secret_key == 'minioadmin':
                raise ValueError('Replace default storage credentials before production')
        return self

    @property
    def celery_broker(self) -> str:
        """Celery broker URL (defaults to Redis if not set)."""
        return self.celery_broker_url or self.redis_url

    @property
    def celery_backend(self) -> str:
        """Celery result backend (defaults to Redis if not set)."""
        return self.celery_result_backend or self.redis_url


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.
    Uses lru_cache to ensure settings are loaded only once.
    """
    return Settings()


# Convenience export
settings = get_settings()
