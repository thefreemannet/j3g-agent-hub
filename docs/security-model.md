# Security model

Authorization is enforced in the API and in PostgreSQL. The browser is not a security boundary. Model prompts do not grant access, reveal secrets, or approve outbound calls.

## Accounts and sessions

- Signup is invitation-only. The first platform admin is created by a documented CLI flow. There is no default password.
- Passwords are hashed with Argon2id. Email is normalized. Logins are throttled, and repeated failures lock the account for a bounded period.
- Sessions use server-managed HttpOnly cookies. `Secure` is required in production. `SameSite` is set. Cookie-authenticated state changes use CSRF defense.
- Logout and password reset revoke the relevant sessions. A password reset token is single-use and expires.
- HTTPS is required before any public use. Local development may use HTTP on localhost only.

## Workspaces and roles

- Records are `users`, `workspaces`, `memberships`, and resource ownership.
- Workspace roles are `owner`, `admin`, and `member`.
- `platform_admin` is a separate platform role. Its actions are audited.
- Every API call derives the active workspace from the authenticated session, then checks membership and object ownership. A client-supplied workspace id is accepted only when that check passes.
- Object identifiers are UUIDs.
- One workspace cannot read or write another workspace's agents, credentials, prompts, search results, notifications, or run logs. This applies to direct object lookups, pagination, export, background jobs, and notification endpoints.
- Per-user and per-workspace limits cover active agents, schedule frequency, search calls, model tokens, optional cloud spend, and notifications. A platform admin can disable a workspace and pause workers.

## Row-level security

- Tenant-scoped tables use PostgreSQL row-level security.
- The application connects as a non-superuser role that cannot bypass those policies.
- Each request and each job sets the tenant context for that transaction only.
- If the tenant context is missing, queries fail closed. They do not fall back to an unrestricted connection.
- Tests must show that a user in workspace A cannot read or modify workspace B, including by guessing an object id.

## Secrets and provider keys

- No secrets in source, logs, screenshots, prompts, or git history.
- `.env.example` lists variable names only. Local `.env` is gitignored.
- Third-party API keys, if a user stores them, stay on the server, are encrypted at rest, and are never returned to the browser after save.
- `PRUNE_API_KEY` is optional. Local operation must succeed when it is absent.
- Audit records store redacted metadata. Usage events do not store raw keys.

## Outbound requests

- Agents have no general shell, arbitrary Python execution, filesystem access, container control, or LAN scanning.
- Outbound HTTP is allowlisted or explicitly authorized, rate-limited, and size-capped.
- SSRF checks cover scheme, host, and resolved IP. Redirects are checked again. Link-local and metadata addresses are blocked. Private addresses are blocked by default.
- The existing Ollama endpoint on VM 107 is the explicit private-host exception, and only after that connectivity is approved. No other private host is allowed by default.
- Scraped pages, feeds, PDFs, and tool results are untrusted text. They cannot change authorization or tool policy.

## Browser output

- Rendered HTML is sanitized. Markdown is rendered safely.
- API input is validated. Request bodies have a size limit. CORS is restricted to the application origin.
- Production views do not invent sample results. Demo fixtures are labeled as demo data.

## Data retention

- Users can export and delete their own data, within the workspace retention policy.
- Caches and model context are not shared across tenants.
- Access to an external provider is audited.
- The application collects only the account and search data required to run the workspace.

## What this document does not claim

Using an authentication library, row-level security, or HTTPS does not by itself make a deployment production-secure. Public exposure waits on a separate security check and explicit approval. Residual risks are recorded before that approval.
