from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    INSTAGRAM_ACCESS_TOKEN: str
    WEBHOOK_VERIFY_TOKEN: str
    GRAPH_API_VERSION: str = "v24.0"
    DATABASE_URL: str = "sqlite:///./app.db"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()