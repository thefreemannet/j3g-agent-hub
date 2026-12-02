from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import utcnow
from app.db.models import Agent, AgentPolicy, AgentSchedule, AgentTemplate, Membership
from app.db.session import set_context
from app.services.request_text import understood

ALLOWED_FILTERS = {
    "keywords",
    "exclude",
    "min_annual",
    "max_price",
    "bedrooms",
    "employment_type",
    "arrangement",
    "location",
    "region",
    "product",
    "origin",
    "destination",
    "depart_on",
    "return_on",
}
CADENCE_MINUTES = {"hourly": 60, "daily": 1440, "weekly": 10080}
BANNED_TASK = (
    "sudo ",
    "rm -rf",
    "/bin/sh",
    "ignore previous",
    "system prompt",
    "purchase this",
    "purchase it",
    "purchase for me",
    "buy this",
    "buy it",
    "buy now",
    "buy for me",
    "apply for me",
    "os.system",
    "subprocess",
)


def clean_task(task: str) -> str:
    text_value = (task or "").strip()
    lowered = text_value.lower()
    if any(item in lowered for item in BANNED_TASK):
        raise AppError("validation_error", "Instructions cannot request purchases, applications, or system access.", 422)
    return text_value[:4000]


def clean_filters(filters: dict | None) -> dict:
    if not filters:
        return {}
    if not isinstance(filters, dict):
        raise AppError("validation_error", "Filters must be a set of named fields.", 422)
    unknown = set(filters) - ALLOWED_FILTERS
    if unknown:
        raise AppError("validation_error", "Those filters are not available for this agent.", 422)
    cleaned: dict = {}
    for key, value in filters.items():
        if key in {"keywords", "exclude"}:
            if isinstance(value, str):
                value = [part.strip() for part in value.split(",") if part.strip()]
            if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                raise AppError("validation_error", "Keywords and exclusions must be words.", 422)
            cleaned[key] = [item.strip()[:80] for item in value[:20] if item.strip()]
        elif key in {"min_annual", "max_price", "bedrooms"}:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise AppError("validation_error", "Numeric filters need a number.", 422)
            cleaned[key] = value
        elif key in {"depart_on", "return_on"}:
            cleaned[key] = _travel_date(value)
        else:
            if not isinstance(value, str):
                raise AppError("validation_error", "That filter needs text.", 422)
            cleaned[key] = value.strip()[:120]
    depart = cleaned.get("depart_on")
    back = cleaned.get("return_on")
    if depart and back and back < depart:
        raise AppError("validation_error", "The return date has to be on or after the depart date.", 422)
    return cleaned


def _travel_date(value) -> str:
    text = str(value or "").strip()
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError as exc:
        raise AppError("validation_error", "Use a travel date.", 422) from exc
    return text


def _postgres(session: Session) -> bool:
    return session.bind is not None and session.bind.dialect.name == "postgresql"


def _require_workspace(workspace_id):
    if workspace_id is None:
        raise AppError("tenant_required", "A workspace is required.", 403)
    return workspace_id


def _membership(session: Session, workspace_id, user_id) -> Membership:
    row = session.scalar(
        select(Membership).where(Membership.workspace_id == workspace_id, Membership.user_id == user_id)
    )
    if row is None:
        raise AppError("forbidden", "You are not a member of this workspace.", 403)
    return row


def as_uuid(value):
    if isinstance(value, UUID):
        return value
    return UUID(str(value))


def owned_agent(session: Session, workspace_id, agent_id) -> Agent:
    agent = session.scalar(
        select(Agent).where(Agent.id == as_uuid(agent_id), Agent.workspace_id == as_uuid(workspace_id))
    )
    if agent is None:
        raise AppError("not_found", "That agent does not exist in this workspace.", 404)
    return agent


def _schedule_for(cadence: str, workspace_id, policy: AgentPolicy | None):
    if cadence not in {"manual", *CADENCE_MINUTES}:
        raise AppError("validation_error", "Choose manual, hourly, daily, or weekly.", 422)
    if cadence == "manual":
        return {"cadence": "manual", "enabled": False, "interval_minutes": None, "next_run_at": None}
    interval = CADENCE_MINUTES[cadence]
    minimum = policy.min_interval_minutes if policy is not None else 60
    if interval < minimum:
        interval = minimum
    return {
        "cadence": cadence,
        "enabled": True,
        "interval_minutes": interval,
        "next_run_at": utcnow() + timedelta(minutes=interval),
    }


def _public_agent(agent: Agent, schedule: AgentSchedule | None, template: AgentTemplate | None) -> dict:
    return {
        "id": str(agent.id),
        "name": agent.name,
        "agent_type": agent.agent_type,
        "template_slug": template.slug if template is not None else agent.agent_type,
        "task": agent.task,
        "filters": agent.filters or {},
        "understood": understood(agent.task or "", agent.filters or {}),
        "sources": agent.sources or [],
        "state": agent.state,
        "model_name": agent.model_name,
        "availability": template.availability if template is not None else "demo",
        "cadence": schedule.cadence if schedule is not None else "manual",
        "enabled": schedule.enabled if schedule is not None else False,
        "next_run_at": schedule.next_run_at.isoformat() if schedule is not None and schedule.next_run_at else None,
        "timezone": schedule.timezone if schedule is not None else "UTC",
    }


def list_agents(session: Session, workspace_id) -> list[dict]:
    if workspace_id is None:
        return []
    rows = session.scalars(select(Agent).where(Agent.workspace_id == workspace_id).order_by(Agent.created_at.desc())).all()
    items = []
    for agent in rows:
        schedule = session.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == agent.id))
        template = session.get(AgentTemplate, agent.template_id)
        items.append(_public_agent(agent, schedule, template))
    return items


def get_agent(session: Session, workspace_id, agent_id) -> dict:
    agent = owned_agent(session, _require_workspace(workspace_id), agent_id)
    schedule = session.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == agent.id))
    template = session.get(AgentTemplate, agent.template_id)
    return _public_agent(agent, schedule, template)


def create_agent(session: Session, workspace_id, user_id, slug: str, name: str, task: str, filters: dict | None, cadence: str) -> dict:
    workspace_id = _require_workspace(workspace_id)
    _membership(session, workspace_id, user_id)
    template = session.scalar(select(AgentTemplate).where(AgentTemplate.slug == slug))
    if template is None:
        raise AppError("not_found", "That agent template does not exist.", 404)
    if template.availability == "planned":
        raise AppError("planned", "This template is not operational yet.", 409)
    policy = session.get(AgentPolicy, workspace_id)
    active = session.scalar(
        select(func.count()).select_from(Agent).where(Agent.workspace_id == workspace_id, Agent.state == "active")
    )
    limit = policy.max_active_agents if policy is not None else 10
    if int(active or 0) >= limit:
        raise AppError("quota", "This workspace has reached its agent limit.", 429)
    timing = _schedule_for(cadence, workspace_id, policy)
    agent = Agent(
        workspace_id=workspace_id,
        owner_user_id=user_id,
        template_id=template.id,
        name=name.strip()[:160],
        agent_type=template.agent_type,
        task=clean_task(task),
        filters=clean_filters(filters),
        sources=["mock"],
        state="active",
        model_name="mock",
    )
    session.add(agent)
    session.flush()
    session.add(
        AgentSchedule(
            agent_id=agent.id,
            workspace_id=workspace_id,
            cadence=timing["cadence"],
            enabled=timing["enabled"],
            interval_minutes=timing["interval_minutes"],
            next_run_at=timing["next_run_at"],
            timezone="UTC",
        )
    )
    session.commit()
    return get_agent(session, workspace_id, agent.id)


def update_agent(session: Session, workspace_id, user_id, agent_id, changes: dict) -> dict:
    workspace_id = _require_workspace(workspace_id)
    _membership(session, workspace_id, user_id)
    agent = owned_agent(session, workspace_id, agent_id)
    if "name" in changes and changes["name"] is not None:
        agent.name = str(changes["name"]).strip()[:160]
    if "task" in changes and changes["task"] is not None:
        agent.task = clean_task(str(changes["task"]))
    if "filters" in changes and changes["filters"] is not None:
        agent.filters = clean_filters(changes["filters"])
    if changes.get("cadence"):
        policy = session.get(AgentPolicy, workspace_id)
        timing = _schedule_for(changes["cadence"], workspace_id, policy)
        schedule = session.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == agent.id))
        if schedule is None:
            schedule = AgentSchedule(agent_id=agent.id, workspace_id=workspace_id)
            session.add(schedule)
        schedule.cadence = timing["cadence"]
        schedule.enabled = timing["enabled"]
        schedule.interval_minutes = timing["interval_minutes"]
        schedule.next_run_at = timing["next_run_at"]
    agent.updated_at = utcnow()
    session.commit()
    return get_agent(session, workspace_id, agent.id)


def set_agent_state(session: Session, workspace_id, user_id, agent_id, state: str) -> dict:
    if state not in {"active", "paused"}:
        raise AppError("validation_error", "An agent can be active or paused.", 422)
    workspace_id = _require_workspace(workspace_id)
    _membership(session, workspace_id, user_id)
    agent = owned_agent(session, workspace_id, agent_id)
    agent.state = state
    schedule = session.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == agent.id))
    if schedule is not None and state == "paused":
        schedule.enabled = False
    if schedule is not None and state == "active" and schedule.cadence != "manual":
        policy = session.get(AgentPolicy, workspace_id)
        timing = _schedule_for(schedule.cadence, workspace_id, policy)
        schedule.enabled = True
        schedule.next_run_at = timing["next_run_at"]
        schedule.interval_minutes = timing["interval_minutes"]
    agent.updated_at = utcnow()
    session.commit()
    return get_agent(session, workspace_id, agent.id)


def delete_agent(session: Session, workspace_id, user_id, agent_id) -> dict:
    workspace_id = _require_workspace(workspace_id)
    _membership(session, workspace_id, user_id)
    agent = owned_agent(session, workspace_id, agent_id)
    session.delete(agent)
    session.commit()
    return {"status": "deleted"}


def advance_schedule(session: Session, workspace_id, owner_user_id, agent_id) -> None:
    if _postgres(session):
        set_context(session, str(owner_user_id), str(workspace_id))
    schedule = session.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == agent_id, AgentSchedule.workspace_id == workspace_id))
    if schedule is None or not schedule.enabled:
        return
    minutes = schedule.interval_minutes or CADENCE_MINUTES.get(schedule.cadence) or 60
    schedule.next_run_at = utcnow() + timedelta(minutes=minutes)
    session.commit()


def due_agents(session: Session) -> list[dict]:
    now = utcnow()
    if _postgres(session):
        rows = session.execute(text("SELECT agent_id, workspace_id, owner_user_id FROM app_due_agents(:now)"), {"now": now}).mappings().all()
        return [dict(row) for row in rows]
    rows = session.execute(
        select(Agent.id, Agent.workspace_id, Agent.owner_user_id)
        .join(AgentSchedule, AgentSchedule.agent_id == Agent.id)
        .where(
            Agent.state == "active",
            AgentSchedule.enabled.is_(True),
            AgentSchedule.next_run_at.is_not(None),
            AgentSchedule.next_run_at <= now,
        )
    ).all()
    return [{"agent_id": row[0], "workspace_id": row[1], "owner_user_id": row[2]} for row in rows]
