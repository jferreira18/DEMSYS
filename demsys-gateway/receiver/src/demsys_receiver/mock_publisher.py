from __future__ import annotations

import logging
import random
import signal
import time
from datetime import UTC, datetime

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from demsys_receiver.receiver import SensorReadings, TelemetryPacket

logger = logging.getLogger(__name__)


class PublisherSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    mqtt_host: str = Field(default="localhost", validation_alias="MQTT_HOST")
    mqtt_port: int = Field(default=1883, validation_alias="MQTT_PORT")
    mqtt_topic: str = Field(
        default="demsys/sensors/garden-node-001/telemetry",
        validation_alias="MQTT_PUBLISH_TOPIC",
    )
    node_id: str = Field(default="garden-node-001", validation_alias="DEMSYS_NODE_ID")
    node_latitude: float = Field(default=41.8240, validation_alias="DEMSYS_NODE_LATITUDE")
    node_longitude: float = Field(default=-71.4128, validation_alias="DEMSYS_NODE_LONGITUDE")
    publish_interval_seconds: float = Field(
        default=10.0, validation_alias="PUBLISH_INTERVAL_SECONDS"
    )
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")


def create_packet(
    node_id: str,
    sequence: int,
    latitude: float = 41.8240,
    longitude: float = -71.4128,
) -> TelemetryPacket:
    return TelemetryPacket(
        schema_version=1,
        node_id=node_id,
        sequence=sequence,
        timestamp=datetime.now(UTC),
        latitude=latitude,
        longitude=longitude,
        battery_voltage=round(random.uniform(3.55, 4.15), 2),
        readings=SensorReadings(
            air_temperature_c=round(random.uniform(18.0, 34.0), 1),
            air_humidity_pct=round(random.uniform(35.0, 85.0), 1),
            soil_moisture_raw=random.randint(1600, 3200),
            soil_temperature_c=round(random.uniform(16.0, 29.0), 1),
            light_lux=round(random.uniform(100.0, 25000.0), 1),
        ),
    )


def connect_with_retry(
    client: mqtt.Client, settings: PublisherSettings, should_stop: list[bool]
) -> None:
    while not should_stop[0]:
        try:
            client.connect(settings.mqtt_host, settings.mqtt_port, keepalive=60)
            return
        except OSError as exc:
            logger.warning(
                "mqtt broker unavailable; retrying",
                extra={"host": settings.mqtt_host, "port": settings.mqtt_port, "error": str(exc)},
            )
            time.sleep(5)


def main() -> None:
    settings = PublisherSettings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    should_stop = [False]

    def handle_shutdown(signum: int, frame: object) -> None:
        del signum, frame
        should_stop[0] = True

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    client = mqtt.Client(
        CallbackAPIVersion.VERSION2,
        client_id=f"{settings.node_id}-mock-publisher",
    )
    client.reconnect_delay_set(min_delay=2, max_delay=60)
    connect_with_retry(client, settings, should_stop)
    client.loop_start()

    sequence = 0
    try:
        while not should_stop[0]:
            packet = create_packet(
                settings.node_id,
                sequence,
                settings.node_latitude,
                settings.node_longitude,
            )
            payload = packet.model_dump_json()
            result = client.publish(settings.mqtt_topic, payload, qos=1)
            result.wait_for_publish(timeout=5)
            logger.info(
                "published mock telemetry",
                extra={"topic": settings.mqtt_topic, "sequence": sequence},
            )
            sequence += 1
            time.sleep(settings.publish_interval_seconds)
    finally:
        client.loop_stop()
        client.disconnect()
        logger.info("mock publisher stopped")


if __name__ == "__main__":
    main()
