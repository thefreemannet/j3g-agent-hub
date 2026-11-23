import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import router
from app.core.config import Settings
from app.core.errors import AppError
from app.db import session as db

logger = logging.getLogger("agent_hub")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        if settings.auto_create_schema:
            db.init_database(settings)
        else:
            db.init_engine(settings)
        yield

    app = FastAPI(title="J3G Agent Hub API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings

    @app.exception_handler(AppError)
    async def app_error(_request, exc: AppError):
        return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code, "message": exc.message}})

    @app.get("/health/live")
    def live():
        return {"status": "live"}

    @app.get("/health/ready")
    def ready():
        database = False
        redis_ok = False
        try:
            with db.SessionLocal() as session:
                session.execute(text("SELECT 1"))
            database = True
        except Exception:
            logger.exception("database readiness check failed")
        try:
            import redis

            client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.5)
            redis_ok = bool(client.ping())
        except Exception:
            redis_ok = False
        body = {"status": "ready" if database else "not_ready", "database": database, "redis": redis_ok}
        return JSONResponse(status_code=200 if database else 503, content=body)

    app.include_router(router)
    return app


app = create_app()


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"level": record.levelname, "logger": record.name, "message": record.getMessage()}
        return json.dumps(payload)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


configure_logging()
