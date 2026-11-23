import os
import re
from datetime import timedelta

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import (
    as_utc,
    expiry,
    hash_password,
    hash_token,
    new_token,
    normalize_email,
    utcnow,
    verify_password,
)
from app.db.models import AgentPolicy, Membership, Session as AuthSession, User, Workspace
from app.db.session import set_context


def _postgres(db: Session) -> bool:
    return db.bind is not None and db.bind.dialect.name == "postgresql"


def _value(row, name: str):
    if row is None:
        return None
    try:
        return row[name]
    except (KeyError, TypeError):
        return getattr(row, name)


def lookup_user(db: Session, email: str):
    if _postgres(db):
        return db.execute(text("SELECT * FROM app_lookup_login(:login)"), {"login": email}).mappings().first()
    return db.scalar(select(User).where(or_(User.email == email, User.username == email)))


def lookup_auth_session(db: Session, token_hash: str):
    if _postgres(db):
        return db.execute(text("SELECT * FROM app_lookup_session(:token_hash)"), {"token_hash": token_hash}).mappings().first()
    return db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash))


def bootstrap_admin(db: Session, email: str, password: str, name: str) -> User:
    email = normalize_email(email)
    existing = lookup_user(db, email)
    if existing is not None:
        raise AppError("conflict", "That email is already registered.", 409)
    user = User(email=email, password_hash=hash_password(password), display_name=name, platform_role="platform_admin")
    workspace = Workspace(name=f"{name} workspace")
    db.add(user)
    db.add(workspace)
    db.flush()
    db.add(Membership(workspace_id=workspace.id, user_id=user.id, role="owner"))
    db.add(AgentPolicy(workspace_id=workspace.id))
    return user


def login(db: Session, settings: Settings, email: str, password: str) -> tuple[str, str, User]:
    login_name = email.strip()
    if "@" in login_name:
        login_name = normalize_email(login_name)
    else:
        login_name = login_name.lower()
    row = lookup_user(db, login_name)
    if row is None:
        raise AppError("unauthorized", "Email or password is incorrect.", 401)
    user_id = _value(row, "id")
    locked_until = as_utc(_value(row, "locked_until"))
    if locked_until is not None and locked_until > utcnow():
        raise AppError("locked", "This account is temporarily locked.", 429)
    if not verify_password(password, _value(row, "password_hash")):
        set_context(db, str(user_id), "")
        user = db.get(User, user_id)
        user.failed_login_count = int(user.failed_login_count or 0) + 1
        if user.failed_login_count >= settings.login_max_failures:
            user.locked_until = utcnow() + timedelta(minutes=settings.login_lock_minutes)
        db.commit()
        raise AppError("unauthorized", "Email or password is incorrect.", 401)
    account_status = _value(row, "account_status") or "approved"
    if account_status == "pending":
        raise AppError("pending", "An administrator has to approve this account before it can sign in.", 403)
    if account_status == "rejected":
        raise AppError("rejected", "This account was not approved.", 403)
    set_context(db, str(user_id), "")
    user = db.get(User, user_id)
    user.failed_login_count = 0
    user.locked_until = None
    membership = db.scalar(select(Membership).where(Membership.user_id == user.id).order_by(Membership.created_at))
    workspace_id = membership.workspace_id if membership is not None else None
    if workspace_id is not None:
        set_context(db, str(user.id), str(workspace_id))
    token = new_token()
    csrf = new_token()
    db.add(
        AuthSession(
            user_id=user.id,
            workspace_id=workspace_id,
            token_hash=hash_token(token),
            csrf_token=csrf,
            expires_at=expiry(days=settings.session_days),
        )
    )
    db.commit()
    return token, csrf, user


def principal_from_token(db: Session, token: str):
    row = lookup_auth_session(db, hash_token(token))
    if row is None or _value(row, "revoked_at") is not None:
        raise AppError("unauthorized", "Sign in is required.", 401)
    expires_at = as_utc(_value(row, "expires_at"))
    if expires_at is not None and expires_at <= utcnow():
        raise AppError("unauthorized", "Sign in is required.", 401)
    user_id = _value(row, "user_id")
    workspace_id = _value(row, "workspace_id")
    set_context(db, str(user_id), str(workspace_id) if workspace_id else "")
    user = db.get(User, user_id)
    if user is None:
        raise AppError("unauthorized", "Sign in is required.", 401)
    return user, row


def logout(db: Session, token: str) -> None:
    row = lookup_auth_session(db, hash_token(token))
    if row is None:
        return
    set_context(db, str(_value(row, "user_id")), str(_value(row, "workspace_id") or ""))
    auth_session = db.get(AuthSession, _value(row, "id"))
    if auth_session is not None:
        auth_session.revoked_at = utcnow()
        db.commit()


def admin_email_from_env() -> str:
    return os.environ.get("INITIAL_ADMIN_EMAIL", "hub-admin@j3gdigital.home.arpa")


_USERNAME = re.compile(r"^[a-z0-9_]{3,32}$")


def register_account(db: Session, email: str, password: str, name: str) -> None:
    email = normalize_email(email)
    display_name = name.strip()
    if len(display_name) < 2:
        raise AppError("validation_error", "Enter your name.", 422)
    password_hash = hash_password(password)
    if not _postgres(db):
        if db.scalar(select(User).where(User.email == email)) is not None:
            raise AppError("conflict", "That email is already registered.", 409)
        db.add(
            User(
                email=email,
                password_hash=password_hash,
                display_name=display_name,
                platform_role="user",
                account_status="pending",
            )
        )
        db.commit()
        return
    try:
        db.execute(
            text("SELECT app_register_pending(:email, :display_name, :password_hash)"),
            {"email": email, "display_name": display_name, "password_hash": password_hash},
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        if "account_exists" in str(exc) or "unique" in str(exc).lower():
            raise AppError("conflict", "That email is already registered.", 409) from exc
        raise


def update_own_login(db: Session, user: User, username: str, password: str) -> User:
    username = username.strip().lower()
    if not _USERNAME.match(username):
        raise AppError("validation_error", "Use 3 to 32 letters, numbers, or underscores.", 422)
    taken = db.scalar(select(User).where(User.username == username, User.id != user.id))
    if taken is not None:
        raise AppError("conflict", "That username is already in use.", 409)
    user.username = username
    user.display_name = username
    if password:
        user.password_hash = hash_password(password)
    db.commit()
    return user


def review_account(db: Session, user_id, status: str) -> None:
    if status not in {"approved", "rejected"}:
        raise AppError("validation_error", "Choose approve or reject.", 422)
    if not _postgres(db):
        raise AppError("unavailable", "Account review requires PostgreSQL.", 500)
    try:
        db.execute(
            text("SELECT app_review_account(:user_id, :status)"),
            {"user_id": str(user_id), "status": status},
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        message = str(exc)
        if "protected_account" in message:
            raise AppError("forbidden", "The administrator account cannot be changed here.", 403) from exc
        if "admin_required" in message:
            raise AppError("forbidden", "An administrator account is required.", 403) from exc
        if "missing_account" in message:
            raise AppError("not_found", "That account does not exist.", 404) from exc
        raise


def list_accounts(db: Session) -> list[dict]:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    usage = {}
    if _postgres(db):
        for row in db.execute(text("SELECT * FROM app_account_usage()")).mappings():
            usage[row["user_id"]] = row
    items = []
    for user in users:
        stats = usage.get(user.id, {})
        last_seen = stats.get("last_seen") if stats else None
        items.append(
            {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "display_name": user.display_name,
                "platform_role": user.platform_role,
                "account_status": user.account_status,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "agents": int(stats.get("agents") or 0) if stats else 0,
                "runs": int(stats.get("runs") or 0) if stats else 0,
                "input_tokens": int(stats.get("input_tokens") or 0) if stats else 0,
                "output_tokens": int(stats.get("output_tokens") or 0) if stats else 0,
                "fee_cents": int(stats.get("fee_cents") or 0) if stats else 0,
                "last_seen": last_seen.isoformat() if last_seen else None,
            }
        )
    return items
