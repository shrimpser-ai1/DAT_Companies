"""Application configuration via pydantic-settings."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Database
    database_url: str = "postgresql://dat:dat@localhost:5432/blocklens"
    db_schema: str = "dat"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # SEC EDGAR API
    sec_user_agent: str = "DAT contact@example.com"
    sec_rate_limit: int = 10  # requests per second
    
    # CoinGecko API
    coingecko_api_key: str = ""
    coingecko_rate_limit: int = 50  # requests per minute
    
    # App settings
    debug: bool = False
    log_level: str = "INFO"
    
    @property
    def async_database_url(self) -> str:
        """Get async database URL for asyncpg."""
        return self.database_url.replace("postgresql://", "postgresql+asyncpg://")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
