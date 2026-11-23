import os
import subprocess
from pathlib import Path

from sqlalchemy import text

from app.core.config import Settings
from app.db import session as db
from app.db.base import Base


def _apply_sql(database_url: str, filename: str) -> None:
    sql_path = Path(__file__).resolve().parent / "db" / filename
    psql_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    subprocess.run(["psql", psql_url, "-v", "ON_ERROR_STOP=1", "-f", str(sql_path)], check=True)


def main() -> None:
    settings = Settings()
    migrate_url = os.environ.get("MIGRATE_DATABASE_URL") or settings.database_url
    settings = settings.model_copy(update={"database_url": migrate_url, "auto_create_schema": False})
    db.init_engine(settings)
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=db.engine)
    if db.engine is None or db.engine.dialect.name != "postgresql":
        return
    with db.engine.connect() as conn:
        rls_ready = conn.execute(text("SELECT 1 FROM pg_policies WHERE policyname = 'users_select'")).first()
    if not rls_ready:
        _apply_sql(migrate_url, "rls.sql")
    _apply_sql(migrate_url, "catalog.sql")
    from app.services.catalog import ensure_catalog

    with db.SessionLocal() as session:
        ensure_catalog(session)
        session.commit()


if __name__ == "__main__":
    main()
