from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import as_utc, expiry, hash_password, hash_token, new_token, normalize_email, utcnow
from app.db.models import Membership, User, WorkspaceInvitation
from app.services.agents import _membership, _postgres


def list_members(session: Session, workspace_id, user_id) -> list[dict]:
    _membership(session, workspace_id, user_id)
    if _postgres(session):
        rows = session.execute(text("SELECT * FROM app_workspace_members(:workspace)"), {"workspace": workspace_id}).mappings().all()
        return [
            {"user_id": str(row["user_id"]), "email": row["email"], "display_name": row["display_name"], "role": row["role"]}
            for row in rows
        ]
    rows = session.execute(
        select(Membership, User).join(User, User.id == Membership.user_id).where(Membership.workspace_id == workspace_id)
    ).all()
    return [
        {"user_id": str(user.id), "email": user.email, "display_name": user.display_name, "role": membership.role}
        for membership, user in rows
    ]


def create_invitation(session: Session, workspace_id, user_id, email: str, role: str) -> dict:
    membership = _membership(session, workspace_id, user_id)
    if membership.role not in {"owner", "admin"}:
        raise AppError("forbidden", "Only an owner or admin can invite members.", 403)
    if role not in {"admin", "member"}:
        raise AppError("validation_error", "Invite someone as admin or member.", 422)
    email = normalize_email(email)
    token = new_token()
    session.add(
        WorkspaceInvitation(
            workspace_id=workspace_id,
            email=email,
            role=role,
            token_hash=hash_token(token),
            expires_at=expiry(days=7),
            invited_by=user_id,
        )
    )
    session.commit()
    return {"token": token, "email": email, "role": role, "expires_in_days": 7}


def accept_invitation(session: Session, token: str, name: str, password: str) -> dict:
    if len((name or "").strip()) < 2:
        raise AppError("validation_error", "Enter the person's name.", 422)
    password_hash = hash_password(password)
    token_hash = hash_token(token)
    if _postgres(session):
        try:
            user_id = session.execute(
                text("SELECT app_accept_invitation(:token_hash, :password_hash, :name)"),
                {"token_hash": token_hash, "password_hash": password_hash, "name": name.strip()},
            ).scalar()
        except Exception as exc:
            session.rollback()
            if "invitation_invalid" in str(exc):
                raise AppError("invitation_invalid", "That invitation is missing or expired.", 404) from exc
            raise
        session.commit()
        return {"status": "accepted", "user_id": str(user_id)}
    invite = session.scalar(select(WorkspaceInvitation).where(WorkspaceInvitation.token_hash == token_hash))
    expires_at = as_utc(invite.expires_at) if invite is not None else None
    if invite is None or invite.accepted_at is not None or expires_at is None or expires_at <= utcnow():
        raise AppError("invitation_invalid", "That invitation is missing or expired.", 404)
    user = session.scalar(select(User).where(User.email == invite.email))
    if user is None:
        user = User(
            email=invite.email,
            password_hash=password_hash,
            display_name=name.strip()[:120],
            platform_role="user",
            account_status="approved",
        )
        session.add(user)
        session.flush()
    existing = session.scalar(
        select(Membership).where(Membership.workspace_id == invite.workspace_id, Membership.user_id == user.id)
    )
    if existing is None:
        session.add(Membership(workspace_id=invite.workspace_id, user_id=user.id, role=invite.role))
    invite.accepted_at = utcnow()
    session.commit()
    return {"status": "accepted", "user_id": str(user.id)}
