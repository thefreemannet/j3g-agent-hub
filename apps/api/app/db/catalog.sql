-- Additive catalog, schedule lookup, and invitation acceptance.
-- Safe to run more than once.

CREATE TABLE IF NOT EXISTS categories (
    id uuid PRIMARY KEY,
    slug varchar(64) UNIQUE NOT NULL,
    name varchar(120) NOT NULL,
    description text NOT NULL,
    icon varchar(32) NOT NULL DEFAULT '',
    sort_order integer NOT NULL DEFAULT 0
);

ALTER TABLE agent_templates ADD COLUMN IF NOT EXISTS category_slug varchar(64) NOT NULL DEFAULT '';
ALTER TABLE agent_templates ADD COLUMN IF NOT EXISTS availability varchar(16) NOT NULL DEFAULT 'planned';
ALTER TABLE agent_templates ADD COLUMN IF NOT EXISTS inputs json NOT NULL DEFAULT '[]';
ALTER TABLE agent_templates ADD COLUMN IF NOT EXISTS tools json NOT NULL DEFAULT '[]';
ALTER TABLE agent_templates ADD COLUMN IF NOT EXISTS output_format text NOT NULL DEFAULT '';

GRANT USAGE ON SCHEMA public TO agent_hub_app;
GRANT SELECT ON categories TO agent_hub_app;

CREATE OR REPLACE FUNCTION app_due_agents(p_now timestamptz)
RETURNS TABLE (agent_id uuid, workspace_id uuid, owner_user_id uuid)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT a.id, a.workspace_id, a.owner_user_id
    FROM agents a
    JOIN agent_schedules s ON s.agent_id = a.id
    JOIN workspaces w ON w.id = a.workspace_id
    LEFT JOIN agent_policies p ON p.workspace_id = w.id
    WHERE a.state = 'active'
      AND s.enabled = true
      AND s.next_run_at IS NOT NULL
      AND s.next_run_at <= p_now
      AND w.disabled = false
      AND COALESCE(p.workers_paused, false) = false
$$;

CREATE OR REPLACE FUNCTION app_workspace_members(p_workspace uuid)
RETURNS TABLE (user_id uuid, email text, display_name text, role text)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
    SELECT u.id, u.email::text, u.display_name::text, m.role::text
    FROM memberships m
    JOIN users u ON u.id = m.user_id
    WHERE m.workspace_id = p_workspace
      AND (
          p_workspace IN (SELECT app_visible_workspace_ids())
          OR app_is_platform_admin()
      )
$$;

CREATE OR REPLACE FUNCTION app_accept_invitation(p_token_hash text, p_password_hash text, p_name text)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
SET row_security = off
AS $$
DECLARE
    inv workspace_invitations%ROWTYPE;
    uid uuid;
BEGIN
    SELECT * INTO inv
    FROM workspace_invitations
    WHERE token_hash = p_token_hash
      AND accepted_at IS NULL
      AND expires_at > now();
    IF inv.id IS NULL THEN
        RAISE EXCEPTION 'invitation_invalid';
    END IF;
    SELECT id INTO uid FROM users WHERE email = lower(trim(inv.email));
    IF uid IS NULL THEN
        uid := gen_random_uuid();
        INSERT INTO users (
            id, email, password_hash, display_name, platform_role, account_status, failed_login_count, created_at
        )
        VALUES (uid, lower(trim(inv.email)), p_password_hash, left(p_name, 120), 'user', 'approved', 0, now());
    END IF;
    INSERT INTO memberships (id, workspace_id, user_id, role, created_at)
    SELECT gen_random_uuid(), inv.workspace_id, uid, inv.role, now()
    WHERE NOT EXISTS (
        SELECT 1 FROM memberships WHERE workspace_id = inv.workspace_id AND user_id = uid
    );
    UPDATE workspace_invitations SET accepted_at = now() WHERE id = inv.id;
    RETURN uid;
END;
$$;

REVOKE ALL ON FUNCTION app_due_agents(timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_workspace_members(uuid) FROM PUBLIC;
REVOKE ALL ON FUNCTION app_accept_invitation(text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app_due_agents(timestamptz) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_workspace_members(uuid) TO agent_hub_app;
GRANT EXECUTE ON FUNCTION app_accept_invitation(text, text, text) TO agent_hub_app;
