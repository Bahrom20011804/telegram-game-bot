"""Bot configuration from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Bot Configuration
    BOT_TOKEN: str
    ADMIN_USER_ID: int

    # Database
    DB_URL: str

    # Redis
    REDIS_URL: str

    # Payment Providers
    CLICK_MERCHANT_ID: str = ""
    CLICK_SECRET_KEY: str = ""

    # Access Control
    REQUIRED_CHANNEL_ID: str = ""

    # Feature Flags
    ENABLE_MAFIA: bool = True
    ENABLE_PATROL: bool = True
    ENABLE_PAYMENTS: bool = True


# Global settings instance
settings = Settings()
