# Operations

## Local run without Docker

This Windows workstation does not have Docker or PostgreSQL installed. For a local UI check, the API can use a SQLite file. That file does not enforce PostgreSQL row-level security. The application still filters every tenant query by the session workspace.

```text
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e apps/api
$env:DATABASE_URL = "sqlite+pysqlite:///./var/dev.db"
$env:AUTO_CREATE_SCHEMA = "true"
.venv\Scripts\python -m app.cli create-admin --email you@example.com --password "<choose one>" --name "Your Name"
.venv\Scripts\python -m uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8000
```

In another shell, from `apps/web`:

```text
npm install
npm run dev
```

Open `http://127.0.0.1:3000`. The web app proxies `/api` to the API.

## Docker Compose

Compose is the intended local stack: `web`, `api`, `worker`, `scheduler`, `postgres`, and `redis`, bound to `127.0.0.1`. From a machine with Docker:

```text
docker compose up --build
```

The API container runs `alembic upgrade head` before Uvicorn. Postgres init creates `agent_hub_migrator` (migration role, BYPASSRLS) and `agent_hub_app` (runtime role, no bypass).

## Health

- `GET /health/live` returns 200 when the process is up.
- `GET /health/ready` returns 200 only when the database answers. Redis is reported and does not by itself fail readiness, because the scheduler can also be run once via `python -m app.cli dispatch-due`.

## Backup

PostgreSQL is the system of record. Back up with `pg_dump` of the `agent_hub` database. Restore with `psql` into an empty database and then run `alembic upgrade head` only if the dump has no schema. Do not restore a dump over a database that other applications use.

Redis is disposable. Losing it drops queued jobs. Durable schedules and results are in PostgreSQL. After a Redis loss, run `dispatch-due` or wait for the next beat tick.

SQLite `var/dev.db` is local scratch. Do not treat it as a backup of the Compose database.

## Rollback

Application rollback is the previous container image plus, if the release included a migration, a restore of the database dump taken before `alembic upgrade`. There is no automatic down-migration in the first release.

## Email and Prune

Both stay off until `SMTP_HOST` or `PRUNE_ENABLED=true` is set in the environment. A missing Prune key does not block startup.
