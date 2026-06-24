from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://privacylens:localpass@localhost:5432/privacylens"
    redis_url: str = "redis://localhost:6379"
    anthropic_api_key: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    environment: str = "development"
    app_version: str = "0.1.0"
    rate_limit_default: str = "120/minute"
    rate_limit_analyze: str = "10/minute"
    rate_limit_search: str = "30/minute"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
