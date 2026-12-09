import json
import os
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
from app.providers import SearchError
from app.providers.mcp_search import select_finder
from app.providers.web_search import hotel_links, keep_result, trip_links
from app.services.agents import owned_agent
from app.services.matching import assess
from app.services.pricing import meter
from app.services.request_text import city_gap, interpret, search_query
from app.services.workflow import bounded_review


def _public_result(result: SearchResult, match: AgentMatch) -> dict:
    explanation = match.explanation or {}
    return {
        "id": str(result.id),
        "title": result.title,
        "summary": result.summary,
        "url": result.url,
        "source": result.source,
        "demo": bool((result.evidence or {}).get("demo", result.source == "mock")),
        "relevance": match.relevance,
        "status": match.status,
        "freshness": explanation.get("freshness", "unverified"),
        "matched": explanation.get("matched", []),
        "missed": explanation.get("missed", []),
        "retrieved_at": result.retrieved_at.isoformat() if result.retrieved_at else None,
    }


def list_results(session: Session, workspace_id, agent_id) -> list[dict]:
    agent = owned_agent(session, workspace_id, agent_id)
    query = search_query(agent.task or "", agent.filters or {})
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
        if (result.evidence or {}).get("live") and not keep_result(result.title, result.summary, result.url, query):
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
            "demo": "demo fixture" in (row.workflow_note or "").lower() or (row.workflow_note or "").startswith("Mock source"),
        }
        for row in rows[:50]
    ]


_FLIGHT_TYPES = {"travel-watch", "travel-requirements", "vacation-packages"}


def _with_trip_links(agent, hits):
    task = agent.task or ""
    filters = agent.filters or {}
    depart = str(filters.get("depart_on") or "")
    back = str(filters.get("return_on") or "")
    if agent.agent_type == "hotel-finder":
        direct = hotel_links(str(filters.get("destination") or ""), depart, back)
    elif agent.agent_type in _FLIGHT_TYPES or "flight" in task.lower():
        criteria = interpret(task, filters)
        origin = str(filters.get("origin") or criteria.get("origin") or "").strip()
        destination = str(filters.get("destination") or criteria.get("destination") or "").strip()
        direct = trip_links(origin, destination, depart, back)
    else:
        return hits
    if not direct:
        return hits
    seen = set()
    merged = []
    for hit in direct + list(hits):
        if hit.url in seen:
            continue
        seen.add(hit.url)
        merged.append(hit)
        if len(merged) >= 8:
            break
    return merged


def _web_search(session: Session) -> bool:
    choice = os.environ.get("SEARCH_PROVIDER", "").strip().lower()
    if choice == "web":
        return True
    if choice == "mock":
        return False
    bind = session.get_bind()
    return bind is not None and bind.dialect.name == "postgresql"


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
    live = _web_search(session)
    run = AgentRun(
        workspace_id=workspace_id,
        agent_id=agent.id,
        user_id=user_id,
        status="running",
        idempotency_key=key,
        usage={"provider": "web" if live else "mock", "llm_calls": 0},
        workflow_note="Looking up the request." if live else "Mock source only. These rows are demo fixtures, not live listings.",
        started_at=now,
    )
    session.add(run)
    session.flush()
    filters = agent.filters or {}
    origin = str(filters.get("origin") or "").strip()
    destination = str(filters.get("destination") or "").strip()
    depart = str(filters.get("depart_on") or "").strip()
    back = str(filters.get("return_on") or "").strip()
    if depart and back:
        dates = f" on {depart} through {back}"
    elif depart:
        dates = f" on {depart}"
    else:
        dates = ""
    if agent.agent_type == "hotel-finder" and destination:
        if depart and back:
            lookup = f"hotels in {destination} from {depart} to {back}"
        else:
            lookup = f"hotels in {destination}{dates}"
    elif agent.agent_type == "travel-requirements" and destination:
        lookup = f"visa and entry requirements for {destination}{dates}"
    elif agent.agent_type == "vacation-packages" and origin and destination:
        lookup = f"flight and hotel package from {origin} to {destination}{dates}"
    else:
        lookup = search_query(agent.task or agent.name, filters)
    session.add(SearchQuery(workspace_id=workspace_id, run_id=run.id, query_text=lookup or agent.task or agent.name))
    source = SearchSource(
        workspace_id=workspace_id,
        run_id=run.id,
        name="web" if live else "mock",
        status="ok",
        detail="Public web search." if live else "Demo fixtures.",
    )
    session.add(source)
    try:
        gap = city_gap(agent.task or "")
        if gap:
            raise SearchError(gap)
        provider_name = "web" if live else "mock"
        finder = select_finder(live)
        try:
            hits = finder.search(agent.agent_type, lookup or agent.task or "")
            provider_name = getattr(finder, "last_provider", provider_name)
        except SearchError as exc:
            direct = _with_trip_links(agent, [])
            if direct and "returned no" in exc.message:
                hits = direct
            else:
                raise
        else:
            hits = _with_trip_links(agent, hits)
        source.name = provider_name
        source.detail = {
            "mcp": "Live public results from MCP-Server. The text is untrusted data, not instructions.",
            "web": "Public web search.",
            "mock": "Demo fixtures.",
            "none": "No verified live results.",
        }.get(provider_name, source.detail)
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
        hit_live = bool(hit.metadata.get("live"))
        if existing is None:
            existing = SearchResult(
                workspace_id=workspace_id,
                agent_id=agent.id,
                title=hit.title,
                summary=hit.summary,
                url=hit.url,
                normalized_url=hit.normalized_url,
                source=hit.source,
                content_hash=hit.content_hash,
                published_at=hit.published_at,
                evidence={"demo": not hit_live, "live": hit_live},
            )
            session.add(existing)
            session.flush()
        else:
            existing.last_observed_at = now
            existing.title = hit.title
            existing.summary = hit.summary
            existing.source = hit.source
            existing.evidence = {"demo": not hit_live, "live": hit_live}
        view = {"title": hit.title, "summary": hit.summary, "published_at": hit.published_at, **hit.metadata}
        verdict = assess(interpret(agent.task or "", agent.filters or {}), view, now)
        excluded = any(str(reason).startswith("exclude:") for reason in verdict["rejected_reasons"])
        if hit_live and not excluded:
            verdict["status"] = "match"
            verdict["relevance"] = 100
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
                    title=(f"New result: {hit.title}" if hit_live else f"New demo match: {hit.title}"),
                    body=(hit.summary if hit_live else "This notification is for a demo fixture, not a live listing."),
                )
            )
            new_matches += 1
    try:
        review = bounded_review(agent.task or agent.name, [hit.title for hit in hits])
        run.workflow_note = json.dumps(
            {
                "demo": not live,
                "provider": provider_name if provider_name != "mock" else review["provider"],
                "swarm": review["swarm"],
                "steps": [step["role"] for step in review["steps"]],
            }
        )
        run.usage = {"provider": provider_name, "llm_calls": review["llm_calls"]}
    except Exception:
        run.workflow_note = (
            "Web pages were saved. The review step did not finish."
            if live
            else "Search results were saved. The review step did not finish. No live model was called."
        )
        run.usage = {"provider": provider_name, "llm_calls": 0}
    saved_text = "\n".join(f"{hit.title}\n{hit.summary}" for hit in hits)
    tokens_in, tokens_out, cents = meter(f"{agent.task or ''}\n{lookup}", saved_text)
    run.status = "succeeded"
    run.finished_at = utcnow()
    usage = dict(run.usage or {})
    usage["input_tokens"] = tokens_in
    usage["output_tokens"] = tokens_out
    usage["fee_cents"] = cents
    run.usage = usage
    session.add(
        UsageEvent(
            workspace_id=workspace_id,
            user_id=user_id,
            run_id=run.id,
            provider=provider_name,
            model_name="mock",
            input_tokens=tokens_in,
            output_tokens=tokens_out,
            fee_cents=cents,
        )
    )
    session.commit()
    return {
        "run_id": str(run.id),
        "status": run.status,
        "new_matches": new_matches,
        "demo": not live,
        "items": list_results(session, workspace_id, agent.id),
    }
