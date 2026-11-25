"use client";

import { useEffect, useState } from "react";
import { AppShell, api, useHub } from "../shell";
import { Alert, Icon } from "../ui";

function Workspace() {
  const { me } = useHub();
  const [members, setMembers] = useState([]);
  const [limit, setLimit] = useState(null);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("member");
  const [invite, setInvite] = useState(null);
  const [error, setError] = useState("");
  const [copyNote, setCopyNote] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    async function load() {
      const [memberResult, policyResult] = await Promise.all([
        api("/api/v1/workspaces/members"),
        api("/api/v1/agent-policies"),
      ]);
      if (!memberResult.response.ok) {
        setError(memberResult.body?.error?.message || "Members could not be loaded.");
        return;
      }
      setMembers(memberResult.body.items || []);
      if (policyResult.response.ok) setLimit(policyResult.body.max_active_agents);
    }
    load();
  }, []);

  const mine = members.find((member) => member.user_id === me?.id || member.email === me?.email);
  const canInvite = mine?.role === "owner" || mine?.role === "admin";
  const link = invite ? `${window.location.origin}/invite?token=${encodeURIComponent(invite.token)}` : "";

  async function onInvite(event) {
    event.preventDefault();
    setError("");
    setCopyNote("");
    setPending(true);
    const result = await api("/api/v1/workspaces/invitations", {
      method: "POST",
      body: JSON.stringify({ email, role }),
    });
    setPending(false);
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The invitation could not be created.");
      return;
    }
    setInvite(result.body);
    setEmail("");
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      setCopyNote("Link copied.");
    } catch {
      setCopyNote("The link could not be copied. Select it and copy it manually.");
    }
  }

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">Workspace</p>
          <h1>One workspace. Your team.</h1>
          <p className="lede">Manage members, invitations, and access.</p>
        </div>
        <span className="badge badge-mint"><Icon name="shield" size={14} /> Private workspace</span>
      </header>
      {error ? <Alert>{error}</Alert> : null}
      <section className="grid-stats" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))" }}>
        <article className="panel"><div className="stat-label"><Icon name="users" /> Members</div><p className="stat-value nums">{members.length}</p></article>
        <article className="panel"><div className="stat-label"><Icon name="shield" /> Your role</div><p className="stat-value" style={{ fontSize: 22, textTransform: "capitalize" }}>{mine?.role || "—"}</p></article>
        <article className="panel"><div className="stat-label"><Icon name="layers" /> Active agent limit</div><p className="stat-value nums">{limit ?? "—"}</p></article>
      </section>
      <section className="panel" style={{ marginBottom: 24 }}>
        <h2>Members</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead>
            <tbody>
              {members.map((member) => (
                <tr key={member.user_id}>
                  <td>{member.display_name}</td>
                  <td>{member.email}</td>
                  <td><span className="badge badge-mint" style={{ textTransform: "capitalize" }}>{member.role}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <div className="split">
        <section className="panel">
          <h2>Invite member</h2>
          {canInvite ? (
            <form onSubmit={onInvite}>
              <p className="help">Email delivery is not configured. Create a link, then copy and share it.</p>
              <div className="row" style={{ alignItems: "end", marginTop: 12 }}>
                <label className="field" style={{ flex: 1 }}>
                  <span>Email address</span>
                  <input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" />
                </label>
                <label className="field" style={{ width: 140 }}>
                  <span>Role</span>
                  <select value={role} onChange={(event) => setRole(event.target.value)}>
                    <option value="member">Member</option>
                    <option value="admin">Admin</option>
                  </select>
                </label>
              </div>
              <button className="btn btn-primary" type="submit" disabled={pending} style={{ width: "100%" }}>{pending ? "Creating" : "Create invitation"}</button>
            </form>
          ) : (
            <p className="help">Only owners and admins can invite members.</p>
          )}
          {link ? (
            <div style={{ marginTop: 16 }}>
              <p className="help">This link expires in {invite.expires_in_days} days. It was created for {invite.email} as {invite.role}.</p>
              <p className="mono" style={{ wordBreak: "break-all", margin: "8px 0" }}>{link}</p>
              <button type="button" className="btn btn-secondary" onClick={copy}>Copy link</button>
              {copyNote ? <p className="help">{copyNote}</p> : null}
            </div>
          ) : null}
        </section>
        <section className="panel">
          <h2>Role reference</h2>
          <p style={{ marginTop: 12 }}><strong>Owner</strong><br /><span className="help">Manage the workspace and invitations.</span></p>
          <p style={{ marginTop: 12 }}><strong>Admin</strong><br /><span className="help">Invite members.</span></p>
          <p style={{ marginTop: 12 }}><strong>Member</strong><br /><span className="help">Use workspace agents.</span></p>
        </section>
      </div>
    </>
  );
}

export default function WorkspacePage() {
  return <AppShell><Workspace /></AppShell>;
}
