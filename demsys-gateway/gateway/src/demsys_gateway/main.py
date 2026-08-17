import logging
import sys
from collections.abc import AsyncIterator, Generator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Query
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from demsys_gateway.config import Settings, get_settings
from demsys_gateway.database import (
    SessionLocal,
    create_database_engine,
    create_session_factory,
    create_tables,
    engine,
)
from demsys_gateway.models import TelemetryReading
from demsys_gateway.mqtt_client import TelemetrySubscriber
from demsys_gateway.pipeline import TelemetryQuery, list_telemetry_readings
from demsys_gateway.schemas import GatewayResponse, HealthResponse, TelemetryReadingResponse


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
        force=True,
    )


def create_app(
    settings: Settings | None = None,
    database_engine: Engine | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)
    resolved_engine = database_engine or create_database_engine(resolved_settings)
    resolved_session_factory = session_factory or create_session_factory(resolved_engine)

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
        create_tables(resolved_engine)
        subscriber: TelemetrySubscriber | None = None
        if resolved_settings.mqtt_enabled:
            subscriber = TelemetrySubscriber(resolved_settings, resolved_session_factory)
            subscriber.start()
        app_instance.state.subscriber = subscriber
        yield
        if subscriber is not None:
            subscriber.stop()

    api = FastAPI(title="DEMSYS Gateway", version="0.1.0", lifespan=lifespan)
    api.state.settings = resolved_settings
    api.state.engine = resolved_engine
    api.state.session_factory = resolved_session_factory

    def db_session() -> Generator[Session, None, None]:
        with resolved_session_factory() as session:
            yield session

    @api.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok", service="demsys-gateway")

    @api.get("/api/v1/gateway", response_model=GatewayResponse)
    def gateway_info() -> GatewayResponse:
        database_label = (
            "sqlite" if resolved_settings.database_url.startswith("sqlite") else "external"
        )
        return GatewayResponse(
            gateway_id=resolved_settings.gateway_id,
            environment=resolved_settings.environment,
            mqtt_host=resolved_settings.mqtt_host,
            mqtt_port=resolved_settings.mqtt_port,
            mqtt_topic=resolved_settings.mqtt_topic,
            database=database_label,
        )

    @api.get("/api/v1/readings", response_model=list[TelemetryReadingResponse])
    def readings(
        session: Annotated[Session, Depends(db_session)],
        limit: Annotated[int, Query(ge=1, le=1000)] = 100,
        node_id: Annotated[str | None, Query(min_length=3, max_length=64)] = None,
        received_after: datetime | None = None,
        received_before: datetime | None = None,
        sensor_after: datetime | None = None,
        sensor_before: datetime | None = None,
        sort: Literal["asc", "desc"] = "desc",
    ) -> list[TelemetryReading]:
        query = TelemetryQuery(
            node_id=node_id,
            received_after=received_after,
            received_before=received_before,
            sensor_after=sensor_after,
            sensor_before=sensor_before,
            limit=limit,
            sort=sort,
        )
        return list_telemetry_readings(session, query)

    return api


app = create_app(
    settings=get_settings(),
    database_engine=engine,
    session_factory=SessionLocal,
)
