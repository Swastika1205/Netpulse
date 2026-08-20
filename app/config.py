from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./netpulse.db"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "change-me-in-production"
    access_token_minutes: int = 30
    check_timeout_seconds: float = 5.0
    max_response_bytes: int = 1_048_576
    check_interval_seconds: int = 30
    incident_failure_threshold: int = 2
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
