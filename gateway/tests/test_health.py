from collections.abc import Generator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from demsys_gateway.config import Settings
from demsys_gateway.database import create_database_engine, create_session_factory, create_tables
from demsys_gateway.main import create_app
from demsys_gateway.models import TelemetryReading
from demsys_gateway.mqtt_client import parse_packet, store_telemetry_packet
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
