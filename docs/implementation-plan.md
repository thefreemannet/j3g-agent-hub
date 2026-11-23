# Implementation plan

Build and verify locally before any HomeLab change. Each milestone is done only when its tests pass. One step is implemented and checked before the next begins.

VM 100, VM 112, and `192.168.120.112` stay a stated later target. They are not created or changed in these milestones. VM 107 is not reconfigured.

## Milestone A — Local stack

Docker Compose brings up project-scoped web, API, PostgreSQL, Redis, and worker services on free local ports.

Done when:

- Readiness endpoints respond.
- Migrations apply.
- Backend and frontend checks run.
- `.env.example` documents every variable.
- The app runs with the mock model and mock search source and needs no paid keys.

## Milestone B — Multi-user security

At least two fictional users exist in separate workspaces.

Done when:

- Each user can change only their own workspace agents and results.
- API and database tests reject cross-tenant reads and writes, including direct object ids, pagination, export, background jobs, and notifications.
- Invitation and role flows pass tests.
- The first admin is created through the CLI. There is no default password.

## Milestone C — Search agents

A user can create a Job Hunter and a Research Monitor from the catalog.

Done when:

- A manual run returns source-grounded fixture results.
- A scheduled run completes while the browser is closed.
- Duplicate results are suppressed.
- A new match creates an in-app notification.
- A failed source is visible and retryable.
- Swarms is used for one bounded research, analysis, and verification workflow, covered by tests.

## Milestone D — Local inference

Workers may call the existing Ollama service on VM 107 only after a read-only connectivity check and explicit approval.

Done when:

- Provider timeout, failure, and concurrency limits are handled and tested.
- No service on VM 107 is restarted, upgraded, or reconfigured.

## Milestone E — Optional Prune

Prune stays off unless credentials and an explicit opt-in are present.

Done when:

- Spend caps and the no-silent-fallback rule are tested.
- Local operation still succeeds with `PRUNE_ENABLED=false` and no Prune key.

## Milestone F — Deployment readiness

Document backup and restore, health checks, TLS and proxy, migration rollback, alerting, hardening, and resource caps.

Done when:

- A separate production checklist exists.
- Nothing is exposed publicly until that checklist and an explicit approval are complete.
- Any new virtual machine is a dedicated Ubuntu host, not a reuse of VM 102, 107, 110, or 111.

## Test minimum

Automated coverage includes authentication, role permissions, row-level tenant isolation, input validation, SSRF checks, job idempotency, duplicate detection, agent timeout, provider failure, notification isolation, and one browser end-to-end path.

## Order of work

1. Repository skeleton and the remaining docs.
2. Compose file, PostgreSQL, Redis, FastAPI, Next.js, and mock health checks.
3. Authentication, invitations, workspace roles, and row-level security.
4. Agent catalog, agent CRUD, and the dashboard.
5. Mock search, normalization, and deterministic matching.
6. Worker, schedules, retries, pause/resume, and in-app notifications.
7. Bounded Swarms workflow against the mock model.
8. Ollama, only after approval.
9. One real search provider, only after license and credentials are verified.
10. Optional email and optional Prune.
11. Security review and an approval-gated deployment.
