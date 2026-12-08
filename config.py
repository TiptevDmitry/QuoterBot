import logging
import sys

from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from exceptions import CommandValidationError
from models import TimeZone, QuoteTime, SendRate, SendWorkers, ThrottleCooldown

log = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str
    db_path: Path
    default_timezone: TimeZone
    default_quote_time: QuoteTime
    send_rate: SendRate
    send_workers: SendWorkers
    throttle_cooldown: ThrottleCooldown


try:
    settings = Settings()
except CommandValidationError as e:
    log.critical("Ошибка валидации настроек: %s", e.bot_errors.name, exc_info=True)
    sys.exit(1)
except ValidationError:
    log.critical("Ошибка валидации настроек", exc_info=True)
    sys.exit(1)
except Exception:
    log.critical("Ошибка с конфигурацией", exc_info=True)
    sys.exit(1)
