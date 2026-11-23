import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db import session as db
from app.db.models import AgentPolicy, AgentTemplate, Category, Membership, UsageEvent
from app.services.agents import create_agent, delete_agent, get_agent, list_agents, set_agent_state, update_agent
from app.services.invitations import accept_invitation, create_invitation, list_members
from app.services.notifications import get_preferences, list_notifications, mark_read, update_preferences
from app.services.runs import list_results, list_runs, run_mock_search
from app.services.accounts import (
    list_accounts,
    login,
    logout,
    principal_from_token,
    register_account,
    review_account,
    update_own_login,
)

router = APIRouter(prefix="/api/v1")
COOKIE = "agent_hub_session"


class LoginBody(BaseModel):
    email: str = ""
    login: str = ""
    password: str


class RegisterBody(BaseModel):
    email: str
    password: str
    name: str = Field(min_length=2, max_length=80)


class OwnAccountBody(BaseModel):
    username: str
    password: str = ""


class ReviewBody(BaseModel):
    status: str


class AgentBody(BaseModel):
    template_slug: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=160)
    task: str = ""
    filters: dict = Field(default_factory=dict)
    cadence: str = "manual"


class AgentPatch(BaseModel):
    name: str | None = None
    task: str | None = None
    filters: dict | None = None
    cadence: str | None = None


class InviteBody(BaseModel):
    email: str
    role: str = "member"


class AcceptInviteBody(BaseModel):
    token: str
    name: str
    password: str


class PreferenceBody(BaseModel):
    in_app_enabled: bool | None = None
    email_enabled: bool | None = None
    digest: str | None = None


def database() -> Session:
    session = db.SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def current_user(request: Request, session: Session = Depends(database)):
    token = request.cookies.get(COOKIE)
    if not token:
        raise AppError("unauthorized", "Sign in is required.", 401)
    user, auth_session = principal_from_token(session, token)
    if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
        sent = request.headers.get("x-csrf-token", "")
        stored = auth_session["csrf_token"] if hasattr(auth_session, "__getitem__") else auth_session.csrf_token
        try:
            stored_value = auth_session["csrf_token"]
        except (KeyError, TypeError):
            stored_value = auth_session.csrf_token
        if not sent or not secrets.compare_digest(sent, stored_value):
            raise AppError("csrf", "The security token did not match.", 403)
    request.state.user = user
    try:
        request.state.workspace_id = auth_session["workspace_id"]
        request.state.csrf_token = auth_session["csrf_token"]
    except (KeyError, TypeError):
        request.state.workspace_id = auth_session.workspace_id
        request.state.csrf_token = auth_session.csrf_token
    return user


def _public_user(user, workspace_id, csrf_token: str) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "username": user.username,
        "display_name": user.display_name,
        "platform_role": user.platform_role,
        "account_status": user.account_status,
        "workspace_id": str(workspace_id) if workspace_id else None,
        "csrf_token": csrf_token,
    }


@router.post("/auth/login")
def auth_login(body: LoginBody, request: Request, response: Response, session: Session = Depends(database)):
    token, csrf, user = login(session, request.app.state.settings, body.login or body.email, body.password)
    membership = session.scalar(select(Membership).where(Membership.user_id == user.id))
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="lax",
        secure=request.app.state.settings.cookie_secure,
        max_age=request.app.state.settings.session_days * 86400,
        path="/",
    )
    return _public_user(user, membership.workspace_id if membership else None, csrf)


@router.post("/auth/register", status_code=201)
def auth_register(body: RegisterBody, session: Session = Depends(database)):
    register_account(session, body.email, body.password, body.name)
    return {"status": "pending"}


@router.post("/auth/account")
def auth_account(body: OwnAccountBody, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    update_own_login(session, user, body.username, body.password)
    return _public_user(user, request.state.workspace_id, request.state.csrf_token)


@router.get("/admin/accounts")
def admin_accounts(session: Session = Depends(database), user=Depends(current_user)):
    if user.platform_role != "platform_admin":
        raise AppError("forbidden", "An administrator account is required.", 403)
    return {"items": list_accounts(session)}


@router.post("/admin/accounts/{user_id}/review")
def admin_review(user_id: UUID, body: ReviewBody, session: Session = Depends(database), user=Depends(current_user)):
    if user.platform_role != "platform_admin":
        raise AppError("forbidden", "An administrator account is required.", 403)
    review_account(session, user_id, body.status)
    return {"status": body.status}


@router.post("/auth/logout")
def auth_logout(request: Request, response: Response, session: Session = Depends(database)):
    token = request.cookies.get(COOKIE)
    if token:
        logout(session, token)
    response.delete_cookie(COOKIE, path="/")
    return {"status": "signed_out"}


@router.get("/auth/me")
def auth_me(request: Request, user=Depends(current_user)):
    return _public_user(user, request.state.workspace_id, request.state.csrf_token)


def _workspace(request: Request):
    if request.state.workspace_id is None:
        raise AppError("tenant_required", "A workspace is required.", 403)
    return request.state.workspace_id


@router.get("/categories")
def categories(session: Session = Depends(database), user=Depends(current_user)):
    del user
    rows = session.scalars(select(Category).order_by(Category.sort_order)).all()
    return {
        "items": [
            {"slug": row.slug, "name": row.name, "description": row.description, "icon": row.icon}
            for row in rows
        ]
    }


@router.get("/agent-templates")
def agent_templates(session: Session = Depends(database), user=Depends(current_user)):
    del user
    rows = session.scalars(select(AgentTemplate).order_by(AgentTemplate.name)).all()
    return {
        "items": [
            {
                "slug": row.slug,
                "name": row.name,
                "description": row.description,
                "agent_type": row.agent_type,
                "category_slug": row.category_slug,
                "availability": row.availability,
                "inputs": row.inputs or [],
                "tools": row.tools or [],
                "output_format": row.output_format,
                "capability_policy": row.capability_policy,
            }
            for row in rows
        ]
    }


@router.get("/agents")
def agents_list(request: Request, session: Session = Depends(database), user=Depends(current_user)):
    del user
    return {"items": list_agents(session, request.state.workspace_id)}


@router.post("/agents", status_code=201)
def agents_create(body: AgentBody, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return create_agent(
        session,
        _workspace(request),
        user.id,
        body.template_slug,
        body.name,
        body.task,
        body.filters,
        body.cadence,
    )


@router.get("/agents/{agent_id}")
def agents_get(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    del user
    return get_agent(session, _workspace(request), agent_id)


@router.patch("/agents/{agent_id}")
def agents_patch(agent_id: UUID, body: AgentPatch, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return update_agent(session, _workspace(request), user.id, agent_id, body.model_dump(exclude_unset=True))


@router.delete("/agents/{agent_id}")
def agents_delete(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return delete_agent(session, _workspace(request), user.id, agent_id)


@router.post("/agents/{agent_id}/pause")
def agents_pause(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return set_agent_state(session, _workspace(request), user.id, agent_id, "paused")


@router.post("/agents/{agent_id}/resume")
def agents_resume(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return set_agent_state(session, _workspace(request), user.id, agent_id, "active")


@router.get("/agents/{agent_id}/results")
def agent_results(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    del user
    return {"demo": True, "items": list_results(session, _workspace(request), agent_id)}


@router.get("/agents/{agent_id}/runs")
def agent_runs(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    del user
    return {"items": list_runs(session, _workspace(request), agent_id)}


@router.post("/agents/{agent_id}/run")
def agent_run(agent_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return run_mock_search(session, _workspace(request), user.id, agent_id)


@router.get("/notifications")
def notifications(request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return {"items": list_notifications(session, request.state.workspace_id, user.id)}


@router.post("/notifications/{notification_id}/read")
def notifications_read(notification_id: UUID, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return mark_read(session, _workspace(request), user.id, notification_id)


@router.get("/notification-preferences")
def notification_preferences(request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return get_preferences(session, _workspace(request), user.id)


@router.patch("/notification-preferences")
def notification_preferences_update(body: PreferenceBody, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return update_preferences(session, _workspace(request), user.id, body.model_dump(exclude_unset=True))


@router.get("/usage")
def usage(request: Request, session: Session = Depends(database), user=Depends(current_user)):
    del user
    workspace_id = request.state.workspace_id
    if workspace_id is None:
        return {"runs": 0, "input_tokens": 0, "output_tokens": 0, "fee_cents": 0}
    rows = session.scalars(select(UsageEvent).where(UsageEvent.workspace_id == workspace_id)).all()
    return {
        "runs": len(rows),
        "input_tokens": sum(row.input_tokens for row in rows),
        "output_tokens": sum(row.output_tokens for row in rows),
        "fee_cents": sum(row.fee_cents for row in rows),
        "provider": "mock",
    }


@router.get("/agent-policies")
def agent_policies(request: Request, session: Session = Depends(database), user=Depends(current_user)):
    del user
    policy = session.get(AgentPolicy, _workspace(request))
    if policy is None:
        return {"max_active_agents": 10, "min_interval_minutes": 60, "workers_paused": False}
    return {
        "max_active_agents": policy.max_active_agents,
        "min_interval_minutes": policy.min_interval_minutes,
        "max_llm_calls_per_run": policy.max_llm_calls_per_run,
        "workers_paused": policy.workers_paused,
    }


@router.get("/workspaces/members")
def workspace_members(request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return {"items": list_members(session, _workspace(request), user.id)}


@router.post("/workspaces/invitations", status_code=201)
def workspace_invite(body: InviteBody, request: Request, session: Session = Depends(database), user=Depends(current_user)):
    return create_invitation(session, _workspace(request), user.id, body.email, body.role)


@router.post("/auth/invitations/accept")
def invitations_accept(body: AcceptInviteBody, session: Session = Depends(database)):
    return accept_invitation(session, body.token, body.name, body.password)
