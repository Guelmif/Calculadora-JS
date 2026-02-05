from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "calendar-notifier"
    environment: str = "dev"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/calendar_notifier"
    timezone: str = "America/Sao_Paulo"

    cron_secret: str = "change-me"
    default_lead_minutes: int = 15
    tolerance_minutes: int = 2

    google_service_account_file: str = "./service-account.json"
    google_calendar_id: str

    sms_provider: str = "smpp"  # smpp or kannel

    smpp_host: str = ""
    smpp_port: int = 2775
    smpp_system_id: str = ""
    smpp_password: str = ""
    smpp_source_addr: str = "CalendarNotifier"

    kannel_url: str = ""
    kannel_username: str = ""
    kannel_password: str = ""
    kannel_sender: str = "CalendarNotifier"


@lru_cache
def get_settings() -> Settings:
    return Settings()
