# API contracts

The running contract is the OpenAPI document served at `/openapi.json`. All product routes are under `/api/v1`.

## Error shape

```json
{"error": {"code": "forbidden", "message": "Not a member of this workspace."}}
```

Validation errors use code `validation_error` and HTTP 422.

## Pagination

List routes accept `limit` (1–100, default 20) and `cursor`. The body is:

```json
{"items": [], "next_cursor": null}
```

The cursor is opaque. Clients pass it back unchanged.

## Authentication

`POST /auth/login` sets an HttpOnly session cookie named `agent_hub_session`. The JSON body includes `csrf_token`. State-changing requests send that value in the `X-CSRF-Token` header. `GET /auth/me` returns the same token for a page reload.

Login, invitation acceptance, and password-reset confirmation do not require a session. Password-reset responses never include the reset token.

## Routes

- Auth: `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `POST /auth/password-reset/request`, `POST /auth/password-reset/confirm`, `POST /invitations/accept`
- Workspaces: `GET/POST /workspaces`, `GET /workspaces/{id}`, `POST /workspaces/{id}/activate`, `GET /workspaces/{id}/members`, `POST /workspaces/{id}/invitations`
- Catalog: `GET /agent-templates`
- Agents: `GET/POST /agents`, `GET/PATCH/DELETE /agents/{id}`, `POST /agents/{id}/run`, `POST /agents/{id}/pause`, `POST /agents/{id}/resume`, `GET /agents/{id}/runs`
- Runs and results: `GET /runs/{id}`, `GET /results`, `GET /results/{id}`, `POST /results/{id}/save`, `POST /results/{id}/dismiss`
- Notifications: `GET /notifications`, `POST /notifications/{id}/read`, `GET/PATCH /notification-preferences`
- Policy and usage: `GET/PATCH /agent-policies`, `GET /usage`
- Health: `GET /health/live`, `GET /health/ready`
- Platform admin: `GET /admin/workspaces`, `POST /admin/workspaces/{id}/disable`, `POST /admin/workspaces/{id}/enable`, `GET /admin/jobs`, `GET /admin/audit`

The active workspace comes from the session. A body or query `workspace_id` is ignored unless it matches a workspace the user belongs to and the user has activated it.
