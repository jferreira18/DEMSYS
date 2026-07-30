import json
from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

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


def parse_packet(payload: bytes) -> TelemetryPacket:
    data = json.loads(payload.decode("utf-8"))
    return TelemetryPacket.model_validate(data)
