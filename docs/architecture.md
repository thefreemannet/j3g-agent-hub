# Architecture

J3G Agent Hub is a self-hosted, multi-user web application. A person signs in, works inside an authorized workspace, and runs specialized search-and-monitor agents. Agents research, summarize, and recommend. They do not apply to jobs, purchase, submit forms, send external messages, or change third-party accounts.

## Runtime

```text
Browser
  |
  v
Next.js UI  -- same-origin /api -->  FastAPI
                                      |
          +---------------------------+---------------------------+
          |                           |                           |
    PostgreSQL                   Redis + Celery              Auth / sessions
    tenant data + RLS            jobs, schedules,            roles, cookies
                                 rate limits
                                      |
                               Worker + scheduler
                                      |
                            Swarms orchestration
                                      |
                    +-----------------+------------------+
                    |                 |                  |
             Search adapters    Model providers    Notifications
             mock, then one     mock, then         in-app first
             approved source    Ollama on VM 107   email only after
                                Prune optional     a verified sender
```

Business rules and authorization live in application code. Model prompts do not decide who may see a workspace, a result, or a secret. Page text, search snippets, and tool output are untrusted input.

## Components

- **Web:** Next.js, TypeScript, React, Tailwind, accessible UI. Desktop first, usable on a phone.
- **API:** Python FastAPI, Pydantic v2, OpenAPI under `/api/v1`. The active workspace comes from the authenticated session. Client-supplied workspace ids are checked, not trusted.
- **Data:** PostgreSQL is authoritative. Tenant-scoped tables use row-level security and a non-superuser application role. Redis holds queues and short-lived operational state only.
- **Jobs:** One scheduler. Schedules, retries, idempotency keys, and hard timeouts are stored and enforced in code. A failed source or model call fails that run and leaves the worker pool up.
- **Agents:** Swarms runs a bounded sequence: research, analysis/matching, and verification. Numeric filters, URL normalization, duplicate detection, rate limits, and notification delivery stay in ordinary code.
- **Search:** A provider-neutral adapter. The first implementation is a deterministic mock. A real source is added only after access, license, cost, and quotas are verified.
- **Models:** `MockModelProvider` is the default for local development and tests. `OllamaModelProvider` calls the existing service on VM 107 only after a read-only connectivity check and explicit approval. `PruneGatewayProvider` stays behind `PRUNE_ENABLED=false` and is never required for local use. Paid providers and cloud fallback require an explicit opt-in. There is no silent switch to a billed API.

## Tenancy

Users, workspaces, memberships, and resource ownership are separate records. Workspace roles are `owner`, `admin`, and `member`. `platform_admin` is a separate audited role. One workspace cannot read another workspace's agents, credentials, prompts, results, notifications, or run logs. Object ids are UUIDs.

## Local development

Docker Compose runs project-scoped `web`, `api`, `worker`, `scheduler`, `postgres`, and `redis` on free local ports. The mock model and mock search source must be enough to exercise the product with no paid keys and no connection to the HomeLab.

## Deployment boundary

Local verification comes before any new virtual machine. The stated later target is a clone of VM 100 as VM 112 at `192.168.120.112`. That clone has not been checked or created. Existing virtual machines, including VM 107, stay unchanged. VM 107 is a service the worker may call. It is not a host this project reconfigures. No public DNS, TLS, firewall, or internet exposure is part of the local build.
