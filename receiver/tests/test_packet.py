from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from demsys_receiver.mock_publisher import create_packet
from demsys_receiver.receiver import TelemetryPacket, parse_packet


def valid_packet_data() -> dict[str, object]:
    return {
        "schema_version": 1,
        "node_id": "garden-node-001",
        "sequence": 7,
        "timestamp": "2026-07-30T02:15:00Z",
        "latitude": 41.8240,
        "longitude": -71.4128,
        "battery_voltage": 3.91,
        "readings": {
            "air_temperature_c": 27.4,
        },
    }


def test_packet_sequence_parsing() -> None:
    payload = (
        b'{"schema_version":1,"node_id":"garden-node-001","sequence":123,'
        b'"timestamp":"2026-07-30T02:15:00Z","latitude":41.824,'
        b'"longitude":-71.4128,"battery_voltage":3.9,"readings":{}}'
    )

    packet = parse_packet(payload)

    assert packet.sequence == 123


def test_optional_sensor_values_can_be_missing() -> None:
    packet = TelemetryPacket.model_validate(valid_packet_data())

    assert packet.timestamp == datetime(2026, 7, 30, 2, 15, tzinfo=UTC)
    assert packet.latitude == 41.8240
    assert packet.longitude == -71.4128
    assert packet.readings.air_temperature_c == 27.4
    assert packet.readings.light_lux is None


def test_invalid_node_id() -> None:
    data = valid_packet_data()
    data["node_id"] = "garden node 001"

    with pytest.raises(ValidationError):
        TelemetryPacket.model_validate(data)


def test_invalid_battery_voltage() -> None:
    data = valid_packet_data()
    data["battery_voltage"] = -1

    with pytest.raises(ValidationError):
        TelemetryPacket.model_validate(data)


def test_invalid_coordinates() -> None:
    data = valid_packet_data()
    data["latitude"] = -91.0

    with pytest.raises(ValidationError):
        TelemetryPacket.model_validate(data)


def test_create_packet_uses_requested_sequence() -> None:
    packet = create_packet("garden-node-001", 55, 41.5, -71.2)

    assert packet.sequence == 55
    assert packet.node_id == "garden-node-001"
    assert packet.latitude == 41.5
    assert packet.longitude == -71.2
