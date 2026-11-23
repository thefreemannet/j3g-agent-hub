import os

from celery import Celery

celery_app = Celery(
    "agent_hub",
    broker=os.environ.get("REDIS_URL", "redis://redis:6379/0"),
    backend=os.environ.get("REDIS_URL", "redis://redis:6379/0"),
)
celery_app.conf.update(
    timezone="UTC",
    beat_schedule={
        "dispatch-due-agents": {
            "task": "app.tasks.worker.dispatch_due",
            "schedule": 60.0,
        }
    },
)


@celery_app.task(name="app.tasks.worker.dispatch_due")
def dispatch_due() -> dict:
    from app.core.config import Settings
    from app.db import session as db
    from app.services.schedule import dispatch_due as run_due

    if db.SessionLocal is None:
        db.init_engine(Settings())
    with db.SessionLocal() as session:
        try:
            return run_due(session)
        except Exception:
            session.rollback()
            return {"status": "error", "ran": 0, "failed": 0, "detail": "The scheduler could not finish this pass."}
