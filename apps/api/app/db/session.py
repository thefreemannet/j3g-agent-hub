from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db.base import Base

engine = None
SessionLocal = None


def _sqlite_connect(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def _clear_tenant_context(dbapi_connection, _connection_record, _connection_proxy=None) -> None:
    """Drop the previous request's identity before a pooled connection is reused."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("SELECT set_config('app.user_id', '', false)")
        cursor.fetchone()
        cursor.execute("SELECT set_config('app.workspace_id', '', false)")
        cursor.fetchone()
    finally:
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
    elif not event.contains(engine, "checkout", _clear_tenant_context):
        event.listen(engine, "checkout", _clear_tenant_context)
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


def _apply_context(connection, user_id: str, workspace_id: str) -> None:
    connection.execute(text("SELECT set_config('app.user_id', :user_id, false)"), {"user_id": user_id})
    connection.execute(
        text("SELECT set_config('app.workspace_id', :workspace_id, false)"),
        {"workspace_id": workspace_id},
    )


def _restore_tenant(session, _transaction, connection) -> None:
    """Saving commits and returns the connection, so the next read starts empty.

    The signed-in user is kept on the session and put back at the start of
    every transaction. Checkout still wipes a connection before another
    request borrows it.
    """
    if connection.dialect.name != "postgresql":
        return
    if "tenant_user_id" not in session.info:
        return
    _apply_context(connection, session.info["tenant_user_id"], session.info.get("tenant_workspace_id", ""))


if not event.contains(Session, "after_begin", _restore_tenant):
    event.listen(Session, "after_begin", _restore_tenant)


def set_context(session, user_id: str | None, workspace_id: str | None) -> None:
    session.info["tenant_user_id"] = user_id or ""
    session.info["tenant_workspace_id"] = workspace_id or ""
    if session.bind is None or session.bind.dialect.name != "postgresql":
        return
    _apply_context(session.connection(), session.info["tenant_user_id"], session.info["tenant_workspace_id"])
