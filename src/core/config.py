"""
Platform configuration with environment-based settings.

Supports multiple deployment environments:
- development
- staging
- production
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Atelier Intelligence"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4

    # Security
    secret_key: SecretStr = Field(default=SecretStr("change-me-in-production"))
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    jwt_refresh_expiration_days: int = 30
    allowed_origins: list[str] = ["http://localhost:3000", "https://app.atelier-intelligence.com"]

    # Database
    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/atelier"
    )
    database_pool_size: int = 20
    database_max_overflow: int = 10

    # Redis
    redis_url: RedisDsn = Field(default="redis://localhost:6379/0")
    redis_cache_ttl: int = 3600

    # Blockchain (Ethereum/Polygon for NFT authentication)
    blockchain_network: str = "polygon-mainnet"
    blockchain_rpc_url: str = ""
    blockchain_private_key: SecretStr = Field(default=SecretStr(""))
    nft_contract_address: str = ""

    # AI Services
    openai_api_key: SecretStr = Field(default=SecretStr(""))
    anthropic_api_key: SecretStr = Field(default=SecretStr(""))
    pinecone_api_key: SecretStr = Field(default=SecretStr(""))
    pinecone_environment: str = "us-east-1"
    pinecone_index_name: str = "atelier-embeddings"

    # Storage (S3-compatible)
    storage_endpoint: str = ""
    storage_access_key: SecretStr = Field(default=SecretStr(""))
    storage_secret_key: SecretStr = Field(default=SecretStr(""))
    storage_bucket_name: str = "atelier-assets"
    storage_region: str = "us-east-1"

    # Payment Processing
    stripe_api_key: SecretStr = Field(default=SecretStr(""))
    stripe_webhook_secret: SecretStr = Field(default=SecretStr(""))

    # Monitoring
    sentry_dsn: str = ""
    log_level: str = "INFO"
    log_format: Literal["json", "console"] = "json"

    # Feature Flags
    enable_blockchain_auth: bool = True
    enable_ai_clienteling: bool = True
    enable_virtual_atelier: bool = True
    enable_heritage_archive: bool = True

    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # Luxury-specific Settings
    default_currency: str = "EUR"
    supported_currencies: list[str] = ["EUR", "USD", "GBP", "CHF", "JPY", "CNY"]
    vat_rate: float = 0.20

    # Tiered Access Levels
    tier_heritage_max_brands: int = 5
    tier_atelier_max_brands: int = 20
    tier_maison_max_brands: int = 100

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
