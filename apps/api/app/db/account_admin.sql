ALTER TABLE users ADD COLUMN IF NOT EXISTS username varchar(64);
ALTER TABLE users ADD COLUMN IF NOT EXISTS account_status varchar(16) NOT NULL DEFAULT 'approved';
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username ON users (username) WHERE username IS NOT NULL;

UPDATE users
SET username = 'thefreemannet', display_name = 'thefreemannet'
WHERE email = 'hub-admin@j3gdigital.home.arpa'
  AND (username IS NULL OR username = '');

CREATE OR REPLACE FUNCTION app_lookup_login(p_login text)
RETURNS TABLE (
    id uuid,
    email text,
    password_hash text,
    display_name text,
    platform_role text,
    failed_login_count integer,
    locked_until timestamptz,
    username text,
    account_status text
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT id, email, password_hash, display_name, platform_role, failed_login_count, locked_until, username, account_status
    FROM users
    WHERE lower(email) = lower(p_login) OR lower(coalesce(username, '')) = lower(p_login)
    LIMIT 1
$$;

CREATE OR REPLACE FUNCTION app_register_pending(p_email text, p_display_name text, p_password_hash text)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
DECLARE
    new_id uuid := gen_random_uuid();
BEGIN
    INSERT INTO users (
        id, email, password_hash, display_name, platform_role, account_status, failed_login_count, created_at
    ) VALUES (
        new_id, lower(p_email), p_password_hash, p_display_name, 'user', 'pending', 0, now()
    );
    RETURN new_id;
EXCEPTION WHEN unique_violation THEN
    RAISE EXCEPTION 'account_exists' USING ERRCODE = 'unique_violation';
END;
$$;

CREATE OR REPLACE FUNCTION app_review_account(p_user_id uuid, p_status text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
DECLARE
    ws uuid := gen_random_uuid();
    person_name text;
BEGIN
    IF NOT app_is_platform_admin() THEN
        RAISE EXCEPTION 'admin_required' USING ERRCODE = '42501';
    END IF;
    IF p_status NOT IN ('approved', 'rejected') THEN
        RAISE EXCEPTION 'bad_status';
    END IF;
    IF EXISTS (SELECT 1 FROM users WHERE id = p_user_id AND platform_role = 'platform_admin') THEN
        RAISE EXCEPTION 'protected_account';
    END IF;
    SELECT display_name INTO person_name FROM users WHERE id = p_user_id;
    IF person_name IS NULL THEN
        RAISE EXCEPTION 'missing_account';
    END IF;
    UPDATE users SET account_status = p_status WHERE id = p_user_id;
    IF p_status = 'approved' AND NOT EXISTS (SELECT 1 FROM memberships WHERE user_id = p_user_id) THEN
        INSERT INTO workspaces (id, name, retention_days, disabled, created_at)
        VALUES (ws, person_name || ' workspace', 90, false, now());
        INSERT INTO memberships (id, workspace_id, user_id, role, created_at)
        VALUES (gen_random_uuid(), ws, p_user_id, 'owner', now());
        INSERT INTO agent_policies (workspace_id, max_active_agents, min_interval_minutes, max_llm_calls_per_run, workers_paused)
        VALUES (ws, 10, 60, 3, false);
    END IF;
    INSERT INTO audit_events (id, actor_user_id, workspace_id, action, metadata_json, created_at)
    VALUES (
        gen_random_uuid(),
        NULLIF(current_setting('app.user_id', true), '')::uuid,
        NULL,
        'account_' || p_status,
        json_build_object('user_id', p_user_id),
        now()
    );
END;
$$;

CREATE OR REPLACE FUNCTION app_account_usage()
RETURNS TABLE (
    user_id uuid,
    agents integer,
    runs integer,
    input_tokens bigint,
    output_tokens bigint,
    fee_cents bigint,
    last_seen timestamptz
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT u.id,
           COALESCE((SELECT count(*) FROM agents a JOIN memberships m ON m.workspace_id = a.workspace_id WHERE m.user_id = u.id), 0)::integer,
           COALESCE((SELECT count(*) FROM agent_runs r JOIN memberships m ON m.workspace_id = r.workspace_id WHERE m.user_id = u.id), 0)::integer,
           COALESCE((SELECT sum(e.input_tokens) FROM usage_events e WHERE e.user_id = u.id), 0)::bigint,
           COALESCE((SELECT sum(e.output_tokens) FROM usage_events e WHERE e.user_id = u.id), 0)::bigint,
           COALESCE((SELECT sum(e.fee_cents) FROM usage_events e WHERE e.user_id = u.id), 0)::bigint,
           (SELECT max(s.created_at) FROM sessions s WHERE s.user_id = u.id)
    FROM users u
    WHERE app_is_platform_admin()
$$;

REVOKE ALL ON FUNCTION app_lookup_login(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_register_pending(text, text, text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_review_account(uuid, text) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_account_usage() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app_lookup_login(text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_register_pending(text, text, text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_review_account(uuid, text) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_account_usage() TO agent_hub_app;
