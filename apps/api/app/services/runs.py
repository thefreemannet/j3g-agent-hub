import json
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import utcnow
from app.db.models import (
    AgentMatch,
    AgentRun,
    AgentTemplate,
    Notification,
    SearchQuery,
    SearchResult,
    SearchSource,
    UsageEvent,
)
from app.providers import MockSearchSource, SearchError
from app.services.agents import owned_agent
from app.services.matching import assess
from app.services.request_text import interpret
from app.services.workflow import bounded_review


def _public_result(result: SearchResult, match: AgentMatch) -> dict:
    explanation = match.explanation or {}
    return {
        "id": str(result.id),
        "title": result.title,
        "summary": result.summary,
        "url": result.url,
        "source": result.source,
        "demo": True,
        "relevance": match.relevance,
        "status": match.status,
        "freshness": explanation.get("freshness", "unverified"),
        "matched": explanation.get("matched", []),
        "missed": explanation.get("missed", []),
        "retrieved_at": result.retrieved_at.isoformat() if result.retrieved_at else None,
    }


def list_results(session: Session, workspace_id, agent_id) -> list[dict]:
    owned_agent(session, workspace_id, agent_id)
    rows = session.execute(
        select(SearchResult, AgentMatch)
        .join(AgentMatch, AgentMatch.result_id == SearchResult.id)
        .where(SearchResult.workspace_id == workspace_id, SearchResult.agent_id == agent_id)
        .order_by(AgentMatch.created_at.desc())
    ).all()
    seen = set()
    items = []
    for result, match in rows:
        if result.id in seen:
            continue
        seen.add(result.id)
        items.append(_public_result(result, match))
    return items


def list_runs(session: Session, workspace_id, agent_id) -> list[dict]:
    owned_agent(session, workspace_id, agent_id)
    rows = session.scalars(
        select(AgentRun).where(AgentRun.workspace_id == workspace_id, AgentRun.agent_id == agent_id).order_by(AgentRun.started_at.desc())
    ).all()
    return [
        {
            "id": str(row.id),
            "status": row.status,
            "error_category": row.error_category,
            "error_message": row.error_message,
            "started_at": row.started_at.isoformat() if row.started_at else None,
            "finished_at": row.finished_at.isoformat() if row.finished_at else None,
            "demo": True,
        }
        for row in rows[:50]
    ]


def run_mock_search(session: Session, workspace_id, user_id, agent_id, idempotency_key: str | None = None) -> dict:
    agent = owned_agent(session, workspace_id, agent_id)
    template = session.get(AgentTemplate, agent.template_id)
    if template is not None and template.availability == "planned":
        raise AppError("planned", "This template is not operational yet.", 409)
    if agent.state != "active":
        raise AppError("paused", "Resume the agent before running it.", 409)
    key = idempotency_key or str(uuid4())
    existing = session.scalar(select(AgentRun).where(AgentRun.agent_id == agent.id, AgentRun.idempotency_key == key))
    if existing is not None:
        return {
            "run_id": str(existing.id),
            "status": existing.status,
            "new_matches": 0,
            "demo": True,
            "idempotent": True,
            "items": list_results(session, workspace_id, agent.id),
        }
    now = utcnow()
    run = AgentRun(
        workspace_id=workspace_id,
        agent_id=agent.id,
        user_id=user_id,
        status="running",
        idempotency_key=key,
        usage={"provider": "mock", "llm_calls": 0},
        workflow_note="Mock source only. These rows are demo fixtures, not live listings.",
        started_at=now,
    )
    session.add(run)
    session.flush()
    session.add(SearchQuery(workspace_id=workspace_id, run_id=run.id, query_text=agent.task or agent.name))
    source = SearchSource(workspace_id=workspace_id, run_id=run.id, name="mock", status="ok", detail="Demo fixtures.")
    session.add(source)
    try:
        hits = MockSearchSource().search(agent.agent_type, agent.task or "")
    except SearchError as exc:
        source.status = "failed"
        source.detail = exc.message
        run.status = "failed"
        run.error_category = "source_failed"
        run.error_message = exc.message
        run.finished_at = utcnow()
        session.commit()
        raise
    new_matches = 0
    for hit in hits:
        existing = session.scalar(
            select(SearchResult).where(SearchResult.agent_id == agent.id, SearchResult.content_hash == hit.content_hash)
        )
        is_new = existing is None
        if existing is None:
            existing = SearchResult(
                workspace_id=workspace_id,
                agent_id=agent.id,
                title=hit.title,
                summary=hit.summary,
                url=hit.url,
                normalized_url=hit.normalized_url,
                source="mock",
                content_hash=hit.content_hash,
                published_at=hit.published_at,
                evidence={"demo": True},
            )
            session.add(existing)
            session.flush()
        else:
            existing.last_observed_at = now
        view = {"title": hit.title, "summary": hit.summary, "published_at": hit.published_at, **hit.metadata}
        verdict = assess(interpret(agent.task or "", agent.filters or {}), view, now)
        match = AgentMatch(
            workspace_id=workspace_id,
            agent_id=agent.id,
            result_id=existing.id,
            run_id=run.id,
            relevance=verdict["relevance"],
            status=verdict["status"],
            explanation=verdict,
        )
        session.add(match)
        session.flush()
        if is_new and verdict["status"] == "match":
            session.add(
                Notification(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    agent_id=agent.id,
                    match_id=match.id,
                    title=f"New demo match: {hit.title}",
                    body="This notification is for a demo fixture, not a live listing.",
                )
            )
            new_matches += 1
    try:
        review = bounded_review(agent.task or agent.name, [hit.title for hit in hits])
        run.workflow_note = json.dumps(
            {"demo": True, "provider": review["provider"], "swarm": review["swarm"], "steps": [step["role"] for step in review["steps"]]}
        )
        run.usage = {"provider": "mock", "llm_calls": review["llm_calls"]}
    except Exception:
        run.workflow_note = "Search results were saved. The review step did not finish. No live model was called."
        run.usage = {"provider": "mock", "llm_calls": 0}
    run.status = "succeeded"
    run.finished_at = utcnow()
    session.add(
        UsageEvent(
            workspace_id=workspace_id,
            user_id=user_id,
            run_id=run.id,
            provider="mock",
            model_name="mock",
            input_tokens=0,
            output_tokens=0,
            fee_cents=0,
        )
    )
    session.commit()
    return {
        "run_id": str(run.id),
        "status": run.status,
        "new_matches": new_matches,
        "demo": True,
        "items": list_results(session, workspace_id, agent.id),
    }
