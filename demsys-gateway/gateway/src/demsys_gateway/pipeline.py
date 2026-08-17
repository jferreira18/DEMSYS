from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from demsys_gateway.models import TelemetryReading
from demsys_gateway.schemas import TelemetryPacket

logger = logging.getLogger(__name__)

SortDirection = Literal["asc", "desc"]


@dataclass(frozen=True)
class TelemetryQuery:
    node_id: str | None = None
    received_after: datetime | None = None
    received_before: datetime | None = None
    sensor_after: datetime | None = None
    sensor_before: datetime | None = None
    limit: int = 100
    sort: SortDirection = "desc"


def store_telemetry_packet(
    session_factory: sessionmaker[Session],
    packet: TelemetryPacket,
    mqtt_topic: str | None = None,
    received_at: datetime | None = None,
) -> TelemetryReading:
    reading = TelemetryReading(
        schema_version=packet.schema_version,
        node_id=packet.node_id,
        sequence=packet.sequence,
        sensor_timestamp=packet.timestamp,
        received_at=received_at or datetime.now(UTC),
        latitude=packet.latitude,
        longitude=packet.longitude,
        battery_voltage=packet.battery_voltage,
        air_temperature_c=packet.readings.air_temperature_c,
        air_humidity_pct=packet.readings.air_humidity_pct,
        soil_moisture_raw=packet.readings.soil_moisture_raw,
        soil_temperature_c=packet.readings.soil_temperature_c,
        light_lux=packet.readings.light_lux,
        mqtt_topic=mqtt_topic,
    )

    with session_factory() as session:
        session.add(reading)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            logger.info(
                "duplicate telemetry ignored",
                extra={"node_id": packet.node_id, "sequence": packet.sequence},
            )
            existing = (
                session.query(TelemetryReading)
                .filter(
                    TelemetryReading.node_id == packet.node_id,
                    TelemetryReading.sequence == packet.sequence,
                )
                .one()
            )
            return existing
        session.refresh(reading)
        return reading


def build_telemetry_query(query: TelemetryQuery) -> Select[tuple[TelemetryReading]]:
    statement = select(TelemetryReading)
    if query.node_id is not None:
        statement = statement.where(TelemetryReading.node_id == query.node_id)
    if query.received_after is not None:
        statement = statement.where(TelemetryReading.received_at >= query.received_after)
    if query.received_before is not None:
        statement = statement.where(TelemetryReading.received_at <= query.received_before)
    if query.sensor_after is not None:
        statement = statement.where(TelemetryReading.sensor_timestamp >= query.sensor_after)
    if query.sensor_before is not None:
        statement = statement.where(TelemetryReading.sensor_timestamp <= query.sensor_before)

    ordering = TelemetryReading.received_at.asc()
    if query.sort == "desc":
        ordering = TelemetryReading.received_at.desc()
    return statement.order_by(ordering, TelemetryReading.id.desc()).limit(query.limit)


def list_telemetry_readings(
    session: Session,
    query: TelemetryQuery,
) -> list[TelemetryReading]:
    statement = build_telemetry_query(query)
    return list(session.scalars(statement).all())
