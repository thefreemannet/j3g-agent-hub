-- Applied only on PostgreSQL, after the tables exist.
-- Runtime role agent_hub_app has no BYPASSRLS. Lookup functions are SECURITY DEFINER.

CREATE OR REPLACE FUNCTION app_visible_workspace_ids()
RETURNS SETOF uuid
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT workspace_id
    FROM memberships
    WHERE user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
$$;

CREATE OR REPLACE FUNCTION app_is_platform_admin()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM users
        WHERE id = NULLIF(current_setting('app.user_id', true), '')::uuid
          AND platform_role = 'platform_admin'
    )
$$;

CREATE OR REPLACE FUNCTION app_lookup_user(p_email text)
RETURNS TABLE (
    id uuid,
    email text,
    password_hash text,
    display_name text,
    platform_role text,
    failed_login_count integer,
    locked_until timestamptz
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT id, email, password_hash, display_name, platform_role, failed_login_count, locked_until
    FROM users
    WHERE email = lower(trim(p_email))
$$;

CREATE OR REPLACE FUNCTION app_lookup_session(p_token_hash text)
RETURNS TABLE (
    id uuid,
    user_id uuid,
    workspace_id uuid,
    csrf_token text,
    expires_at timestamptz,
    revoked_at timestamptz
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT id, user_id, workspace_id, csrf_token, expires_at, revoked_at
    FROM sessions
    WHERE token_hash = p_token_hash
$$;

CREATE OR REPLACE FUNCTION app_lookup_invitation(p_token_hash text)
RETURNS TABLE (
    id uuid,
    workspace_id uuid,
    email text,
    role text,
    expires_at timestamptz,
    accepted_at timestamptz
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT id, workspace_id, email, role, expires_at, accepted_at
    FROM workspace_invitations
    WHERE token_hash = p_token_hash
$$;

CREATE OR REPLACE FUNCTION app_lookup_reset(p_token_hash text)
RETURNS TABLE (
    id uuid,
    user_id uuid,
    expires_at timestamptz,
    used_at timestamptz
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT id, user_id, expires_at, used_at
    FROM password_reset_tokens
    WHERE token_hash = p_token_hash
$$;

CREATE OR REPLACE FUNCTION app_due_agent_ids(p_now timestamptz)
RETURNS TABLE (agent_id uuid, workspace_id uuid)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT a.id, a.workspace_id
    FROM agents a
    JOIN agent_schedules s ON s.agent_id = a.id
    JOIN workspaces w ON w.id = a.workspace_id
    JOIN agent_policies p ON p.workspace_id = w.id
    WHERE a.state = 'active'
      AND s.enabled = true
      AND s.next_run_at IS NOT NULL
      AND s.next_run_at <= p_now
      AND w.disabled = false
      AND p.workers_paused = false
$$;

CREATE OR REPLACE FUNCTION app_add_member(p_workspace uuid, p_user uuid, p_role text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
BEGIN
    IF p_role NOT IN ('owner', 'admin', 'member') THEN
        RAISE EXCEPTION 'invalid role';
    END IF;
    INSERT INTO memberships (id, workspace_id, user_id, role, created_at)
    VALUES (gen_random_uuid(), p_workspace, p_user, p_role, now());
END;
$$;

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'users', 'workspaces', 'memberships', 'workspace_invitations', 'sessions',
        'password_reset_tokens', 'agent_policies', 'agents', 'agent_schedules',
        'agent_runs', 'search_queries', 'search_sources', 'search_results',
        'agent_matches', 'notifications', 'notification_preferences',
        'delivery_attempts', 'provider_configs', 'usage_events', 'audit_events'
    ]
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', table_name);
    END LOOP;
END $$;

CREATE POLICY users_select ON users FOR SELECT
    USING (
        id = NULLIF(current_setting('app.user_id', true), '')::uuid
        OR app_is_platform_admin()
    );
CREATE POLICY users_insert ON users FOR INSERT
    WITH CHECK (id = NULLIF(current_setting('app.user_id', true), '')::uuid);
CREATE POLICY users_update ON users FOR UPDATE
    USING (id = NULLIF(current_setting('app.user_id', true), '')::uuid)
    WITH CHECK (id = NULLIF(current_setting('app.user_id', true), '')::uuid);

CREATE POLICY workspaces_select ON workspaces FOR SELECT
    USING (id IN (SELECT app_visible_workspace_ids()) OR app_is_platform_admin());
CREATE POLICY workspaces_insert ON workspaces FOR INSERT
    WITH CHECK (NULLIF(current_setting('app.user_id', true), '') IS NOT NULL);
CREATE POLICY workspaces_update ON workspaces FOR UPDATE
    USING (id IN (SELECT app_visible_workspace_ids()) OR app_is_platform_admin())
    WITH CHECK (id IN (SELECT app_visible_workspace_ids()) OR app_is_platform_admin());

CREATE POLICY memberships_select ON memberships FOR SELECT
    USING (
        user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
        OR workspace_id IN (SELECT app_visible_workspace_ids())
        OR app_is_platform_admin()
    );
CREATE POLICY memberships_insert ON memberships FOR INSERT
    WITH CHECK (
        user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
        AND role = 'owner'
    );

CREATE POLICY tenant_invites ON workspace_invitations
    USING (workspace_id IN (SELECT app_visible_workspace_ids()))
    WITH CHECK (workspace_id IN (SELECT app_visible_workspace_ids()));
CREATE POLICY tenant_sessions ON sessions
    USING (user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)
    WITH CHECK (user_id = NULLIF(current_setting('app.user_id', true), '')::uuid);
CREATE POLICY tenant_resets ON password_reset_tokens
    USING (user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)
    WITH CHECK (user_id = NULLIF(current_setting('app.user_id', true), '')::uuid);

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'agent_policies', 'agents', 'agent_schedules', 'agent_runs', 'search_queries',
        'search_sources', 'search_results', 'agent_matches', 'notifications',
        'notification_preferences', 'delivery_attempts', 'provider_configs', 'usage_events'
    ]
    LOOP
        EXECUTE format(
            'CREATE POLICY tenant_%I ON %I USING (workspace_id IN (SELECT app_visible_workspace_ids())) WITH CHECK (workspace_id IN (SELECT app_visible_workspace_ids()))',
            table_name, table_name
        );
    END LOOP;
END $$;

CREATE POLICY audit_select ON audit_events FOR SELECT
    USING (
        workspace_id IN (SELECT app_visible_workspace_ids())
        OR app_is_platform_admin()
    );
CREATE POLICY audit_insert ON audit_events FOR INSERT
    WITH CHECK (
        workspace_id IN (SELECT app_visible_workspace_ids())
        OR app_is_platform_admin()
    );

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO agent_hub_app;
GRANT USAGE ON SCHEMA public TO agent_hub_app;
GRANT SELECT ON agent_templates TO agent_hub_app;
REVOKE INSERT, UPDATE, DELETE ON agent_templates FROM agent_hub_app;
REVOKE UPDATE (platform_role) ON users FROM agent_hub_app;

REVOKE ALL ON FUNCTION app_visible_workspace_ids() FROM PUBLIC;
REVOKE ALL ON FUNCTION app_is_platform_admin() FROM PUBLIC;
REVOKE ALL ON FUNCTION app_lookup_user(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_lookup_session(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_lookup_invitation(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_lookup_reset(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_due_agent_ids(timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_add_member(uuid, uuid, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app_visible_workspace_ids() TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_is_platform_admin() TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_lookup_user(text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_lookup_session(text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_lookup_invitation(text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_lookup_reset(text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_due_agent_ids(timestamptz) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_add_member(uuid, uuid, text) TO agent_hub_app;
