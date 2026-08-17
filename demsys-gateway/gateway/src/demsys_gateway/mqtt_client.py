from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from pydantic import ValidationError
from sqlalchemy.orm import Session, sessionmaker

from demsys_gateway.config import Settings
from demsys_gateway.models import TelemetryReading
from demsys_gateway.pipeline import store_telemetry_packet
from demsys_gateway.schemas import TelemetryPacket

logger = logging.getLogger(__name__)


def parse_packet(payload: bytes) -> TelemetryPacket:
    data = json.loads(payload.decode("utf-8"))
    return TelemetryPacket.model_validate(data)


class TelemetrySubscriber:
    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        packet_handler: Callable[
            [sessionmaker[Session], TelemetryPacket, str | None], TelemetryReading
        ] = store_telemetry_packet,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._packet_handler = packet_handler
        self._client = mqtt.Client(
            CallbackAPIVersion.VERSION2,
            client_id=f"{settings.gateway_id}-api",
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        self._client.reconnect_delay_set(min_delay=2, max_delay=60)
        self._started = False
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            if self._started:
                return
            try:
                self._client.connect_async(self._settings.mqtt_host, self._settings.mqtt_port, 60)
                self._client.loop_start()
                self._started = True
                logger.info(
                    "mqtt subscriber started",
                    extra={
                        "host": self._settings.mqtt_host,
                        "port": self._settings.mqtt_port,
                        "topic": self._settings.mqtt_topic,
                    },
                )
            except OSError:
                logger.exception("mqtt broker unavailable; subscriber will not start")

    def stop(self) -> None:
        with self._lock:
            if not self._started:
                return
            self._client.loop_stop()
            self._client.disconnect()
            self._started = False
            logger.info("mqtt subscriber stopped")

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.ConnectFlags,
        reason_code: object,
        properties: object | None,
    ) -> None:
        del userdata, flags, properties
        if reason_code == 0:
            client.subscribe(self._settings.mqtt_topic)
            logger.info("mqtt connected", extra={"topic": self._settings.mqtt_topic})
        else:
            logger.warning("mqtt connection failed", extra={"reason_code": str(reason_code)})

    def _on_disconnect(
        self,
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.DisconnectFlags,
        reason_code: object,
        properties: object | None,
    ) -> None:
        del client, userdata, flags, properties
        logger.warning("mqtt disconnected", extra={"reason_code": str(reason_code)})

    def _on_message(
        self,
        client: mqtt.Client,
        userdata: object,
        message: mqtt.MQTTMessage,
    ) -> None:
        del client, userdata
        try:
            packet = parse_packet(message.payload)
            self._packet_handler(self._session_factory, packet, message.topic)
            logger.info(
                "telemetry stored",
                extra={"node_id": packet.node_id, "sequence": packet.sequence},
            )
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError):
            logger.warning("invalid telemetry packet ignored", exc_info=True)
        except Exception:
            logger.exception("failed to store telemetry packet")
