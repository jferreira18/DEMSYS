from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = Field(default="development", validation_alias="DEMSYS_ENV")
    gateway_id: str = Field(default="gateway-001", validation_alias="DEMSYS_GATEWAY_ID")
    mqtt_host: str = Field(default="mqtt", validation_alias="MQTT_HOST")
    mqtt_port: int = Field(default=1883, validation_alias="MQTT_PORT")
    mqtt_topic: str = Field(
        default="demsys/sensors/+/telemetry",
        validation_alias="MQTT_TOPIC",
    )
    database_url: str = Field(
        default="sqlite:////app/data/demsys.db",
        validation_alias="DATABASE_URL",
    )
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    mqtt_enabled: bool = Field(default=True, validation_alias="DEMSYS_MQTT_ENABLED")


@lru_cache
def get_settings() -> Settings:
    return Settings()
