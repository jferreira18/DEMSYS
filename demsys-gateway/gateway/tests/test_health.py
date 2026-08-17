from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from demsys_gateway.config import Settings
from demsys_gateway.database import create_database_engine, create_session_factory, create_tables
from demsys_gateway.main import create_app
from demsys_gateway.models import TelemetryReading
from demsys_gateway.mqtt_client import parse_packet
from demsys_gateway.pipeline import (
    TelemetryQuery,
    list_telemetry_readings,
    store_telemetry_packet,
)
from demsys_gateway.schemas import TelemetryPacket


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(
        DEMSYS_ENV="test",
        DEMSYS_GATEWAY_ID="gateway-test",
        MQTT_HOST="localhost",
        MQTT_PORT=1883,
        MQTT_TOPIC="demsys/sensors/+/telemetry",
        DATABASE_URL=f"sqlite:///{tmp_path}/test.db",
        LOG_LEVEL="INFO",
        DEMSYS_MQTT_ENABLED=False,
    )


@pytest.fixture()
def client(settings: Settings) -> Generator[TestClient, None, None]:
    engine = create_database_engine(settings)
    session_factory = create_session_factory(engine)
    app = create_app(settings=settings, database_engine=engine, session_factory=session_factory)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def session_factory(settings: Settings) -> sessionmaker[Session]:
    engine = create_database_engine(settings)
    create_tables(engine)
    return create_session_factory(engine)


def valid_packet_data() -> dict[str, object]:
    return {
        "schema_version": 1,
        "node_id": "garden-node-001",
        "sequence": 42,
        "timestamp": "2026-07-30T02:15:00Z",
        "latitude": 41.8240,
        "longitude": -71.4128,
        "battery_voltage": 3.91,
        "readings": {
            "air_temperature_c": 27.4,
            "air_humidity_pct": 68.2,
            "soil_moisture_raw": 2380,
            "soil_temperature_c": 24.1,
            "light_lux": 18400,
        },
    }


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "demsys-gateway"}


def test_telemetry_schema_validation() -> None:
    packet = TelemetryPacket.model_validate(valid_packet_data())

    assert packet.node_id == "garden-node-001"
    assert packet.timestamp == datetime(2026, 7, 30, 2, 15, tzinfo=UTC)
    assert packet.latitude == 41.8240
    assert packet.longitude == -71.4128


def test_missing_optional_sensor_values() -> None:
    data = valid_packet_data()
    data["readings"] = {"air_temperature_c": 22.0}

    packet = TelemetryPacket.model_validate(data)

    assert packet.readings.air_temperature_c == 22.0
    assert packet.readings.soil_temperature_c is None


def test_invalid_node_id() -> None:
    data = valid_packet_data()
    data["node_id"] = "bad node id"

    with pytest.raises(ValidationError):
        TelemetryPacket.model_validate(data)


def test_invalid_battery_voltage() -> None:
    data = valid_packet_data()
    data["battery_voltage"] = 12.0

    with pytest.raises(ValidationError):
        TelemetryPacket.model_validate(data)


def test_invalid_coordinates() -> None:
    data = valid_packet_data()
    data["latitude"] = 120.0
    data["longitude"] = -200.0

    with pytest.raises(ValidationError):
        TelemetryPacket.model_validate(data)


def test_packet_sequence_parsing() -> None:
    payload = (
        b'{"schema_version":1,"node_id":"garden-node-001","sequence":99,'
        b'"timestamp":"2026-07-30T02:15:00Z","latitude":41.824,'
        b'"longitude":-71.4128,"battery_voltage":3.9,"readings":{}}'
    )

    packet = parse_packet(payload)

    assert packet.sequence == 99
    assert packet.latitude == 41.824


def test_database_insertion(settings: Settings) -> None:
    engine = create_database_engine(settings)
    session_factory = create_session_factory(engine)
    create_tables(engine)
    packet = TelemetryPacket.model_validate(valid_packet_data())

    stored = store_telemetry_packet(
        session_factory, packet, "demsys/sensors/garden-node-001/telemetry"
    )

    with session_factory() as session:
        row = session.get(TelemetryReading, stored.id)

    assert row is not None
    assert row.node_id == "garden-node-001"
    assert row.sequence == 42
    assert row.latitude == 41.8240
    assert row.longitude == -71.4128


def test_duplicate_packet_sequence_is_idempotent(
    session_factory: sessionmaker[Session],
) -> None:
    packet = TelemetryPacket.model_validate(valid_packet_data())

    first = store_telemetry_packet(session_factory, packet)
    second = store_telemetry_packet(session_factory, packet)

    with session_factory() as session:
        rows = list(session.scalars(select(TelemetryReading)).all())

    assert second.id == first.id
    assert len(rows) == 1


def test_reading_query_filters_by_node_and_sensor_time(
    session_factory: sessionmaker[Session],
) -> None:
    first_data = valid_packet_data()
    first_data["node_id"] = "garden-node-001"
    first_data["sequence"] = 1
    first_data["timestamp"] = "2026-07-30T02:00:00Z"
    second_data = valid_packet_data()
    second_data["node_id"] = "garden-node-001"
    second_data["sequence"] = 2
    second_data["timestamp"] = "2026-07-30T03:00:00Z"
    other_node_data = valid_packet_data()
    other_node_data["node_id"] = "greenhouse-001"
    other_node_data["sequence"] = 1
    other_node_data["timestamp"] = "2026-07-30T04:00:00Z"

    store_telemetry_packet(session_factory, TelemetryPacket.model_validate(first_data))
    store_telemetry_packet(session_factory, TelemetryPacket.model_validate(second_data))
    store_telemetry_packet(session_factory, TelemetryPacket.model_validate(other_node_data))

    with session_factory() as session:
        readings = list_telemetry_readings(
            session,
            TelemetryQuery(
                node_id="garden-node-001",
                sensor_after=datetime(2026, 7, 30, 2, 30, tzinfo=UTC),
                sort="asc",
            ),
        )

    assert [reading.sequence for reading in readings] == [2]


def test_readings_endpoint_supports_future_query_filters(settings: Settings) -> None:
    engine = create_database_engine(settings)
    session_factory = create_session_factory(engine)
    app = create_app(settings=settings, database_engine=engine, session_factory=session_factory)
    create_tables(engine)

    base_time = datetime(2026, 7, 30, 2, 0, tzinfo=UTC)
    for sequence in range(3):
        data = valid_packet_data()
        data["sequence"] = sequence
        data["timestamp"] = (base_time + timedelta(hours=sequence)).isoformat()
        store_telemetry_packet(
            session_factory,
            TelemetryPacket.model_validate(data),
            received_at=base_time + timedelta(minutes=sequence),
        )

    with TestClient(app) as test_client:
        response = test_client.get(
            "/api/v1/readings",
            params={
                "node_id": "garden-node-001",
                "sensor_after": "2026-07-30T02:30:00Z",
                "sort": "asc",
            },
        )

    assert response.status_code == 200
    assert [reading["sequence"] for reading in response.json()] == [1, 2]
