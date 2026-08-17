from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from demsys_gateway.config import Settings, get_settings
from demsys_gateway.models import Base


def create_database_engine(settings: Settings | None = None) -> Engine:
    resolved_settings = settings or get_settings()
    connect_args = {"check_same_thread": False}
    if not resolved_settings.database_url.startswith("sqlite"):
        connect_args = {}
    return create_engine(resolved_settings.database_url, connect_args=connect_args)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


engine = create_database_engine()
SessionLocal = create_session_factory(engine)


def create_tables(database_engine: Engine) -> None:
    Base.metadata.create_all(bind=database_engine)


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session
