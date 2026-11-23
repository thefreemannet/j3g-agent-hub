# Deployment checklist

VM 112 is already running the hub at `192.168.120.112`. `http://agents.j3gdigital.com` reaches it through Nginx Proxy Manager with no TLS. Cookie secure is false because the public URL is HTTP. Postgres and Redis are not published. Ollama on VM 107 is not called while `LLM_PROVIDER=mock`. Prune and SMTP stay off.

## Still open before calling this production

- [ ] HTTPS and `COOKIE_SECURE=true` before treating the public URL as production.
- [ ] `pg_dump` backup and a restore drill on a throwaway database.
- [ ] Review logs for leaked tokens, passwords, and API keys.
- [ ] Leave VM 107 unchanged. A switch to Ollama needs a separate approval and a read-only connectivity check.
- [ ] Leave Prune off until a key, a spend cap, and an explicit opt-in exist.

## Already true

- [x] The stack runs with the mock model and mock search and no paid keys.
- [x] The app role is not a superuser and row-level security is enabled on tenant tables.
- [x] The first admin was created with the CLI. The password is only in `/opt/j3g-agent-hub/initial-admin.txt`.
- [x] `.env` on the host is mode 600 and is not in git.
- [x] The reverse proxy forwards the web port. Postgres and Redis are not reachable from the internet.

## Rollback

The catalog change is additive: new `categories` table and new columns on `agent_templates`. Rolling it back means leaving those columns in place and redeploying the previous images. Do not drop the Postgres volume.

## Health

`GET /health/live` and `GET /health/ready` on the API. Ready is 200 when Postgres answers. Redis is reported and does not by itself fail readiness.
