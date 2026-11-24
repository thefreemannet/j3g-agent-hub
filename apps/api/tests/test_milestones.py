from datetime import timedelta
from uuid import UUID

import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import as_utc, utcnow, validate_password
from app.core.ssrf import validate_outbound_url
from app.db import session as db
from app.db.models import AgentPolicy, AgentRun, Membership, Notification, User
from app.providers import SearchError
from app.providers.models import OllamaModelProvider, resolve_model
from app.services.accounts import bootstrap_admin, login
from app.services.agents import create_agent, list_agents
from app.services.catalog import catalog_counts, ensure_catalog
from app.services.invitations import accept_invitation, create_invitation
from app.services.notifications import list_notifications
from app.services.runs import run_mock_search
from app.services.schedule import dispatch_due
from app.services.workflow import bounded_review


@pytest.fixture()
def database():
    settings = Settings(database_url="sqlite+pysqlite:///:memory:", auto_create_schema=True, llm_provider="mock")
    db.init_database(settings)
    session = db.SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _settings(**kwargs):
    base = dict(database_url="sqlite+pysqlite:///:memory:", llm_provider="mock", login_max_failures=2)
    base.update(kwargs)
    return Settings(**base)


def _owner(session, email, name):
    user = bootstrap_admin(session, email, "Testpass1234", name)
    session.commit()
    membership = session.scalar(select(Membership).where(Membership.user_id == user.id))
    return user, membership.workspace_id


def test_catalog_is_complete_and_repeatable(database):
    counts = catalog_counts()
    assert counts["categories"] == 12
    assert counts["requested"] == 48
    ensure_catalog(database)
    database.commit()
    from app.db.models import AgentTemplate, Category

    assert database.scalar(select(func.count()).select_from(Category)) == 12
    assert database.scalar(select(func.count()).select_from(AgentTemplate)) == counts["templates"]
    ensure_catalog(database)
    database.commit()
    assert database.scalar(select(func.count()).select_from(AgentTemplate)) == counts["templates"]


def test_every_template_has_a_demo_source(database):
    from app.providers import MockSearchSource
    from app.services.catalog import TEMPLATES

    source = MockSearchSource()
    assert len(TEMPLATES) >= 48
    for item in TEMPLATES:
        assert item["availability"] == "demo"
        hits = source.search(item["slug"], "watch")
        assert len(hits) >= 1
        assert "demo" in hits[0].summary.lower() or hits[0].source == "mock"
    user, workspace_id = _owner(database, "owner@example.com", "Owner")
    agent = create_agent(database, workspace_id, user.id, "salary-tracker", "Pay", "watch pay", {}, "manual")
    result = run_mock_search(database, workspace_id, user.id, agent["id"])
    assert result["demo"] is True
    assert result["status"] == "succeeded"
    assert len(result["items"]) >= 1


def test_cross_tenant_results_and_notifications_stay_separate(database):
    first, first_workspace = _owner(database, "first@example.com", "First")
    second, second_workspace = _owner(database, "second@example.com", "Second")
    agent = create_agent(database, first_workspace, first.id, "job-hunter", "Roles", "platform", {}, "manual")
    run_mock_search(database, first_workspace, first.id, agent["id"])
    with pytest.raises(AppError) as caught:
        run_mock_search(database, second_workspace, second.id, agent["id"])
    assert caught.value.code == "not_found"
    assert list_agents(database, second_workspace) == []
    assert list_notifications(database, second_workspace, second.id) == []
    assert len(list_notifications(database, first_workspace, first.id)) > 0


def test_duplicate_run_does_not_duplicate_notifications(database):
    user, workspace_id = _owner(database, "dup@example.com", "Dup")
    agent = create_agent(database, workspace_id, user.id, "research-monitor", "Desk", "topics", {}, "manual")
    first = run_mock_search(database, workspace_id, user.id, agent["id"])
    second = run_mock_search(database, workspace_id, user.id, agent["id"])
    assert first["new_matches"] > 0
    assert second["new_matches"] == 0
    assert database.scalar(select(func.count()).select_from(Notification)) == first["new_matches"]


def test_same_idempotency_key_runs_once(database):
    user, workspace_id = _owner(database, "key@example.com", "Key")
    agent = create_agent(database, workspace_id, user.id, "job-hunter", "Roles", "platform", {}, "manual")
    run_mock_search(database, workspace_id, user.id, agent["id"], idempotency_key="slot-1")
    again = run_mock_search(database, workspace_id, user.id, agent["id"], idempotency_key="slot-1")
    assert again["idempotent"] is True
    assert database.scalar(select(func.count()).select_from(AgentRun)) == 1


def test_failed_source_is_recorded_and_can_be_retried(database):
    user, workspace_id = _owner(database, "fail@example.com", "Fail")
    agent = create_agent(database, workspace_id, user.id, "job-hunter", "Roles", "force-source-failure", {}, "manual")
    with pytest.raises(SearchError):
        run_mock_search(database, workspace_id, user.id, agent["id"])
    failed = database.scalar(select(AgentRun))
    assert failed.status == "failed"
    assert failed.error_category == "source_failed"
    from app.services.agents import update_agent

    update_agent(database, workspace_id, user.id, agent["id"], {"task": "platform"})
    recovered = run_mock_search(database, workspace_id, user.id, agent["id"])
    assert recovered["status"] == "succeeded"


def test_schedule_runs_without_a_browser(database):
    user, workspace_id = _owner(database, "sched@example.com", "Sched")
    agent = create_agent(database, workspace_id, user.id, "job-hunter", "Roles", "platform", {}, "hourly")
    from app.db.models import AgentSchedule

    schedule = database.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == UUID(agent["id"])))
    schedule.next_run_at = utcnow() - timedelta(minutes=5)
    database.commit()
    result = dispatch_due(database)
    assert result["ran"] == 1
    database.refresh(schedule)
    assert as_utc(schedule.next_run_at) > utcnow() - timedelta(seconds=5)
    assert database.scalar(select(func.count()).select_from(AgentRun)) == 1


def test_invitation_adds_a_member_without_sharing_a_private_agent(database):
    owner, workspace_id = _owner(database, "owner2@example.com", "Owner")
    create_agent(database, workspace_id, owner.id, "job-hunter", "Private", "platform", {}, "manual")
    invited = create_invitation(database, workspace_id, owner.id, "member@example.com", "member")
    accepted = accept_invitation(database, invited["token"], "Member Person", "Memberpass1234")
    member = database.get(User, UUID(accepted["user_id"]))
    membership = database.scalar(select(Membership).where(Membership.user_id == member.id))
    assert membership.role == "member"
    with pytest.raises(AppError) as caught:
        create_invitation(database, workspace_id, member.id, "other@example.com", "member")
    assert caught.value.code == "forbidden"
    other, other_workspace = _owner(database, "other-owner@example.com", "Other")
    assert list_agents(database, other_workspace) == []
    assert other.email.startswith("other-owner")


def test_lockout_and_password_rules(database):
    _owner(database, "lock@example.com", "Lock")
    settings = _settings()
    with pytest.raises(AppError):
        validate_password("short")
    with pytest.raises(AppError):
        login(database, settings, "lock@example.com", "wrong-password-1")
    with pytest.raises(AppError) as caught:
        login(database, settings, "lock@example.com", "wrong-password-2")
    assert caught.value.code in {"unauthorized", "locked"}
    with pytest.raises(AppError) as locked:
        login(database, settings, "lock@example.com", "Testpass1234")
    assert locked.value.code == "locked"


def test_ssrf_blocks_private_hosts_and_allows_the_ollama_host():
    with pytest.raises(AppError):
        validate_outbound_url("http://127.0.0.1/secret")
    allowed = validate_outbound_url("http://192.168.120.107:11434/api/tags", allow_hosts={"192.168.120.107"})
    assert allowed.endswith("/api/tags")


def test_provider_timeout_busy_and_prune_does_not_fall_back():
    settings = Settings(
        llm_provider="ollama",
        ollama_base_url="http://192.168.120.107:11434",
        agent_timeout_seconds=1,
        llm_fallback="prune",
    )

    class TimeoutClient:
        def post(self, *args, **kwargs):
            raise httpx.TimeoutException("slow")

        def get(self, *args, **kwargs):
            raise httpx.TimeoutException("slow")

    provider = OllamaModelProvider(settings, client=TimeoutClient())
    with pytest.raises(AppError) as timed_out:
        provider.complete("hello")
    assert timed_out.value.code == "provider_timeout"

    import threading

    gate = threading.BoundedSemaphore(1)
    gate.acquire()
    busy = OllamaModelProvider(settings, client=TimeoutClient(), gate=gate)
    with pytest.raises(AppError) as blocked:
        busy.complete("hello")
    assert blocked.value.code == "provider_busy"

    prune_settings = Settings(llm_provider="prune", prune_enabled=False, llm_fallback="ollama")
    with pytest.raises(AppError) as prune_error:
        resolve_model(prune_settings).complete("hello")
    assert prune_error.value.code == "prune_disabled"


def test_bounded_workflow_caps_mock_steps():
    review = bounded_review("watch public notices", ["Demo notice"])
    assert review["provider"] == "mock"
    assert review["llm_calls"] <= 3
    assert [step["role"] for step in review["steps"]] == ["research", "analysis", "verification"]
    assert "live model" in review["steps"][0]["note"]


def test_a_sentence_keeps_only_demo_results_that_fit(database):
    user, workspace_id = _owner(database, "trip@example.com", "Trip")
    agent = create_agent(
        database,
        workspace_id,
        user.id,
        "travel-requirements",
        "Trip",
        "flight under 300 from miami to arizona",
        {},
        "manual",
    )
    result = run_mock_search(database, workspace_id, user.id, agent["id"])
    matches = [item for item in result["items"] if item["status"] == "match"]
    left_out = [item for item in result["items"] if item["status"] != "match"]
    assert matches
    assert any("miami" in f"{item['title']} {item['summary']}".lower() for item in matches)
    assert any("240" in item["summary"] for item in matches)
    assert any("health document" in item["title"].lower() for item in left_out)
    assert agent["understood"].startswith("A demo result is kept only when it fits")


def test_instructions_cannot_request_a_purchase(database):
    user, workspace_id = _owner(database, "safe@example.com", "Safe")
    with pytest.raises(AppError) as caught:
        create_agent(database, workspace_id, user.id, "shopping", "Cart", "please purchase this now", {}, "manual")
    assert caught.value.code == "validation_error"


def test_quota_limits_active_agents(database):
    user, workspace_id = _owner(database, "quota@example.com", "Quota")
    policy = database.get(AgentPolicy, workspace_id)
    policy.max_active_agents = 1
    database.commit()
    create_agent(database, workspace_id, user.id, "job-hunter", "One", "platform", {}, "manual")
    with pytest.raises(AppError) as caught:
        create_agent(database, workspace_id, user.id, "research-monitor", "Two", "topics", {}, "manual")
    assert caught.value.code == "quota"
