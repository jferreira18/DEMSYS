from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

NodeId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$")]


class SensorReadings(BaseModel):
    air_temperature_c: float | None = None
    air_humidity_pct: float | None = Field(default=None, ge=0, le=100)
    soil_moisture_raw: int | None = Field(default=None, ge=0)
    soil_temperature_c: float | None = None
    light_lux: float | None = Field(default=None, ge=0)


class TelemetryPacket(BaseModel):
    schema_version: int = Field(default=1, ge=1, le=1)
    node_id: NodeId
    sequence: int = Field(ge=0)
    timestamp: datetime
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    battery_voltage: float = Field(gt=0, le=6)
    readings: SensorReadings

    @field_validator("timestamp")
    @classmethod
    def require_utc_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("timestamp must include UTC timezone information")
        return value.astimezone(UTC)


class TelemetryReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    schema_version: int
    node_id: str
    sequence: int
    sensor_timestamp: datetime
    received_at: datetime
    latitude: float | None
    longitude: float | None
    battery_voltage: float
    air_temperature_c: float | None
    air_humidity_pct: float | None
    soil_moisture_raw: int | None
    soil_temperature_c: float | None
    light_lux: float | None
    mqtt_topic: str | None


class HealthResponse(BaseModel):
    status: str
    service: str


class GatewayResponse(BaseModel):
    gateway_id: str
    environment: str
    mqtt_host: str
    mqtt_port: int
    mqtt_topic: str
    database: str
