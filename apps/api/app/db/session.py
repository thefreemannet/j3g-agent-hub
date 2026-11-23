from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import Base

engine = None
SessionLocal = None


def _sqlite_connect(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_engine(settings: Settings):
    global engine, SessionLocal
    url = settings.database_url
    kwargs = {"future": True, "pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
    engine = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        event.listen(engine, "connect", _sqlite_connect)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    return engine


def init_database(settings: Settings) -> None:
    init_engine(settings)
    if settings.auto_create_schema:
        from app.db import models  # noqa: F401

        Base.metadata.create_all(bind=engine)
        with SessionLocal() as session:
            from app.services.catalog import ensure_catalog

            ensure_catalog(session)
            session.commit()


def set_context(session, user_id: str | None, workspace_id: str | None) -> None:
    if session.bind is None or session.bind.dialect.name != "postgresql":
        return
    session.execute(text("SELECT set_config('app.user_id', :user_id, true)"), {"user_id": user_id or ""})
    session.execute(
        text("SELECT set_config('app.workspace_id', :workspace_id, true)"),
        {"workspace_id": workspace_id or ""},
    )
