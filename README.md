# J3G Agent Hub

Self-hosted workspace for agents that watch a topic and keep the results. Agents use labeled demo fixtures. They cannot apply, buy, book, or contact anyone.

## What you need to run the agents

- Docker and Docker Compose.
- A copy of this repository.
- Two passwords in a `.env` file next to `docker-compose.yml`. Copy `.env.example` and replace both values. `APP_DB_PASSWORD` must match the `agent_hub_app` password in `infra/postgres/init.sql` (`replace-at-deploy` unless you change both before the first start). `MIGRATE_DB_PASSWORD` is the database owner password.
- No model key, search key, or mail server. The stack runs with the mock model and mock search. Ollama, Prune, and email stay off unless you turn them on later.

Compose starts Postgres, Redis, the API, the worker, the scheduler, and the web app.

```text
docker compose up --build
```

Open `http://127.0.0.1:3000`. The API is on port 8000. Postgres and Redis are not published.

Create the first administrator inside the API container. The password needs at least 12 characters, with a letter and a number.

```text
docker compose exec api python -m app.cli create-admin --email you@example.com --password "<choose one>" --name "Your Name"
```

Then, in the browser:

1. Sign in.
2. On Marketplace, search for a template and choose it.
3. Name the agent, say what it should watch, and press Create agent.
4. On the agent page, press Run.

Run stores demo results for that agent. Choose Every hour, Every day, or Every week to let the worker and scheduler run it later. The shortest schedule is one hour.

`GET /health/ready` on port 8000 returns 200 when Postgres answers.

## Documents

- [Architecture](docs/architecture.md)
- [Security model](docs/security-model.md)
- [Implementation plan](docs/implementation-plan.md)
- [Decision log](docs/decision-log.md)
- [Operations](docs/operations.md)
- [Deployment checklist](docs/deployment-checklist.md)
