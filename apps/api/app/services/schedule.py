from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AgentSchedule
from app.db.session import set_context
from app.services.agents import advance_schedule, due_agents
from app.services.runs import run_mock_search


def dispatch_due(session: Session) -> dict:
    due = due_agents(session)
    ran = 0
    failed = 0
    for row in due:
        agent_id = row["agent_id"]
        workspace_id = row["workspace_id"]
        owner_user_id = row["owner_user_id"]
        if session.bind is not None and session.bind.dialect.name == "postgresql":
            set_context(session, str(owner_user_id), str(workspace_id))
        schedule = session.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == agent_id))
        slot = schedule.next_run_at.isoformat() if schedule is not None and schedule.next_run_at else "due"
        try:
            run_mock_search(
                session,
                workspace_id,
                owner_user_id,
                agent_id,
                idempotency_key=f"schedule:{agent_id}:{slot}",
            )
            ran += 1
        except Exception:
            failed += 1
        advance_schedule(session, workspace_id, owner_user_id, agent_id)
    if not due:
        return {"status": "idle", "ran": 0, "failed": 0, "detail": "No agents are due."}
    return {"status": "ok", "ran": ran, "failed": failed}
