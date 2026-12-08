from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str
    db_path: str
    default_timezone: str
    default_quote_time: str
    send_rate: int
    send_workers: int
    throttle_cooldown: float


settings = Settings()
