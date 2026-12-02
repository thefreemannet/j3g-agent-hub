from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import utcnow
from app.db.models import Notification, NotificationPreference


def list_notifications(session: Session, workspace_id, user_id) -> list[dict]:
    if workspace_id is None:
        return []
    rows = session.scalars(
        select(Notification)
        .where(Notification.workspace_id == workspace_id, Notification.user_id == user_id)
        .order_by(Notification.created_at.desc())
    ).all()
    return [
        {
            "id": str(row.id),
            "title": row.title,
            "body": row.body,
            "agent_id": str(row.agent_id) if row.agent_id else None,
            "read": row.read_at is not None,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "demo": "demo fixture" in (row.body or "").lower() or (row.title or "").lower().startswith("new demo match"),
        }
        for row in rows[:500]
    ]


def mark_read(session: Session, workspace_id, user_id, notification_id) -> dict:
    row = session.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.workspace_id == workspace_id,
            Notification.user_id == user_id,
        )
    )
    if row is None:
        raise AppError("not_found", "That notification does not exist in this workspace.", 404)
    if row.read_at is None:
        row.read_at = utcnow()
        session.commit()
    return {"id": str(row.id), "read": True}


def get_preferences(session: Session, workspace_id, user_id) -> dict:
    row = session.scalar(
        select(NotificationPreference).where(
            NotificationPreference.workspace_id == workspace_id,
            NotificationPreference.user_id == user_id,
        )
    )
    if row is None:
        return {"in_app_enabled": True, "email_enabled": False, "digest": "immediate", "email_delivery": "not_configured"}
    return {
        "in_app_enabled": row.in_app_enabled,
        "email_enabled": row.email_enabled,
        "digest": row.digest,
        "email_delivery": "not_configured",
    }


def update_preferences(session: Session, workspace_id, user_id, changes: dict) -> dict:
    row = session.scalar(
        select(NotificationPreference).where(
            NotificationPreference.workspace_id == workspace_id,
            NotificationPreference.user_id == user_id,
        )
    )
    if row is None:
        row = NotificationPreference(workspace_id=workspace_id, user_id=user_id)
        session.add(row)
    if "in_app_enabled" in changes and changes["in_app_enabled"] is not None:
        row.in_app_enabled = bool(changes["in_app_enabled"])
    if "digest" in changes and changes["digest"] in {"immediate", "daily"}:
        row.digest = changes["digest"]
    if changes.get("email_enabled") is True:
        row.email_enabled = False
    elif changes.get("email_enabled") is False:
        row.email_enabled = False
    session.commit()
    return get_preferences(session, workspace_id, user_id)
