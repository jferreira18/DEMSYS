from __future__ import annotations

import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "gateway" / "src"))
sys.path.insert(0, str(ROOT_DIR / "receiver" / "src"))

from demsys_gateway.config import Settings
from demsys_gateway.database import (
    create_database_engine,
    create_session_factory,
    create_tables,
)
from demsys_gateway.models import TelemetryReading
from demsys_gateway.mqtt_client import TelemetrySubscriber
from demsys_receiver.mock_publisher import create_packet

NODE_ID = "garden-node-001"
TOPIC = f"demsys/sensors/{NODE_ID}/telemetry"
PACKET_COUNT = 3


def publish_sensor_packets(settings: Settings) -> None:
    client = mqtt.Client(
        CallbackAPIVersion.VERSION2, client_id=f"{NODE_ID}-stream-test"
    )
    client.connect(settings.mqtt_host, settings.mqtt_port, keepalive=60)
    client.loop_start()
    try:
        for sequence in range(PACKET_COUNT):
            packet = create_packet(NODE_ID, sequence)
            result = client.publish(TOPIC, packet.model_dump_json(), qos=1)
            result.wait_for_publish(timeout=5)
            if not result.is_published():
                raise RuntimeError(f"packet {sequence} was not published")
    finally:
        client.loop_stop()
        client.disconnect()


def wait_for_gateway_readings(
    session_factory: sessionmaker[Session],
    expected_count: int,
    timeout_seconds: float = 10.0,
) -> list[TelemetryReading]:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        with session_factory() as session:
            readings = list(
                session.scalars(
                    select(TelemetryReading)
                    .where(TelemetryReading.node_id == NODE_ID)
                    .order_by(TelemetryReading.sequence)
                ).all()
            )
        if len(readings) >= expected_count:
            return readings
        time.sleep(0.25)

    raise TimeoutError(
        f"gateway did not store {expected_count} readings within {timeout_seconds}s"
    )


def test_sensor_stream_to_gateway() -> None:
    with TemporaryDirectory() as temp_dir:
        settings = Settings(
            DEMSYS_ENV="test",
            DEMSYS_GATEWAY_ID="gateway-stream-test",
            MQTT_HOST="localhost",
            MQTT_PORT=1883,
            MQTT_TOPIC="demsys/sensors/+/telemetry",
            DATABASE_URL=f"sqlite:///{Path(temp_dir) / 'sensor-stream-test.db'}",
            LOG_LEVEL="INFO",
            DEMSYS_MQTT_ENABLED=True,
        )
        engine = create_database_engine(settings)
        session_factory = create_session_factory(engine)
        create_tables(engine)

        subscriber = TelemetrySubscriber(settings, session_factory)
        subscriber.start()
        try:
            time.sleep(1)
            publish_sensor_packets(settings)
            readings = wait_for_gateway_readings(session_factory, PACKET_COUNT)
        finally:
            subscriber.stop()

    sequences = [reading.sequence for reading in readings[-PACKET_COUNT:]]
    assert sequences == list(range(PACKET_COUNT))


def main() -> None:
    test_sensor_stream_to_gateway()
    print(f"Stream test passed: {PACKET_COUNT} packets reached the gateway.")


if __name__ == "__main__":
    main()
