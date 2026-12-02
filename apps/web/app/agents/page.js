"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell, api } from "../shell";
import { Alert, ConfirmDialog, EmptyState, Icon, StatusBadge, cadenceLabel, formatUtc } from "../ui";

function Agents() {
  const [agents, setAgents] = useState([]);
  const [extra, setExtra] = useState({});
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [busy, setBusy] = useState("");
  const [menu, setMenu] = useState("");
  const [pendingDelete, setPendingDelete] = useState(null);

  async function load() {
    const result = await api("/api/v1/agents");
    if (!result.response.ok) {
      setError(result.body?.error?.message || "Agents could not be loaded.");
      return;
    }
    const items = result.body.items || [];
    setAgents(items);
    const details = await Promise.all(items.map(async (agent) => {
      const [runs, results] = await Promise.all([
        api(`/api/v1/agents/${agent.id}/runs`),
        api(`/api/v1/agents/${agent.id}/results`),
      ]);
      return [agent.id, {
        lastRun: runs.body.items?.[0]?.started_at || null,
        matches: (results.body.items || []).filter((item) => item.status === "match" && !item.demo).length,
      }];
    }));
    setExtra(Object.fromEntries(details));
  }

  useEffect(() => { load(); }, []);

  async function act(agent, path) {
    setError("");
    setBusy(agent.id + path);
    const result = await api(`/api/v1/agents/${agent.id}/${path}`, { method: "POST", body: "{}" });
    setBusy("");
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The agent could not be updated.");
      return;
    }
    setToast(path === "run" ? "Search finished." : path === "pause" ? "Agent paused." : "Agent resumed.");
    await load();
  }

  async function remove(agent) {
    setBusy(agent.id + "delete");
    const result = await api(`/api/v1/agents/${agent.id}`, { method: "DELETE" });
    setBusy("");
    setPendingDelete(null);
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The agent could not be deleted.");
      return;
    }
    setToast("Agent deleted.");
    await load();
  }

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">My agents</p>
          <h1>Your agents. On watch.</h1>
          <p className="lede">Manage independent watchers, schedules, and saved results.</p>
        </div>
        <Link className="btn btn-primary" href="/marketplace"><Icon name="plus" /> Create agent</Link>
      </header>
      {error ? <Alert>{error}</Alert> : null}
      {agents.length === 0 ? (
        <section className="panel">
          <EmptyState title="No agents yet" action={<Link className="btn btn-primary" href="/marketplace">Create agent</Link>}>
            Agents you create stay in this workspace.
          </EmptyState>
        </section>
      ) : (
        <section className="panel table-wrap">
          <table>
            <thead>
              <tr>
                <th>Agent</th><th>Schedule</th><th>Last run</th><th>Next run</th><th>Matches</th><th>Status</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {agents.map((agent) => {
                const info = extra[agent.id];
                const paused = agent.state !== "active";
                return (
                  <tr key={agent.id}>
                    <td><Link href={`/agents/${agent.id}`}>{agent.name}</Link><div className="stat-note">{agent.template_slug}</div></td>
                    <td>{cadenceLabel(agent.cadence)}</td>
                    <td className="nums">{info?.lastRun ? formatUtc(info.lastRun) : "No run yet"}</td>
                    <td className="nums">{agent.next_run_at ? formatUtc(agent.next_run_at) : "Not scheduled"}</td>
                    <td className="nums">{info ? info.matches : "—"}</td>
                    <td><StatusBadge state={agent.state} /></td>
                    <td>
                      <div className="row">
                        <button type="button" className="btn btn-secondary" disabled={paused || busy === agent.id + "run"} title={paused ? "Resume the agent before running it." : "Run search"} onClick={() => act(agent, "run")}>
                          <Icon name="play" size={16} /> {busy === agent.id + "run" ? "Running" : "Run"}
                        </button>
                        {paused ? (
                          <button type="button" className="btn btn-ghost" disabled={busy === agent.id + "resume"} onClick={() => act(agent, "resume")}>Resume</button>
                        ) : (
                          <button type="button" className="btn btn-icon btn-ghost" aria-label="Pause" disabled={busy === agent.id + "pause"} onClick={() => act(agent, "pause")}><Icon name="pause" size={16} /></button>
                        )}
                        <Link className="btn btn-icon btn-ghost" href={`/agents/${agent.id}`} aria-label={`Edit ${agent.name}`}><Icon name="pencil" size={16} /></Link>
                        <div className="menu">
                          <button type="button" className="btn btn-icon btn-ghost" aria-label={`More actions for ${agent.name}`} aria-expanded={menu === agent.id} onClick={() => setMenu(menu === agent.id ? "" : agent.id)}>
                            <Icon name="more" size={16} />
                          </button>
                          {menu === agent.id ? (
                            <div className="menu-pop" role="menu">
                              <button type="button" className="danger" role="menuitem" onClick={() => { setMenu(""); setPendingDelete(agent); }}>Delete</button>
                            </div>
                          ) : null}
                        </div>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
      )}
      {pendingDelete ? (
        <ConfirmDialog
          title={`Delete ${pendingDelete.name}?`}
          body="This also removes its saved results."
          confirmLabel="Delete agent"
          pending={busy === pendingDelete.id + "delete"}
          onCancel={() => setPendingDelete(null)}
          onConfirm={() => remove(pendingDelete)}
        />
      ) : null}
      {toast ? <div className="toast" role="status">{toast}</div> : null}
    </>
  );
}

export default function AgentsPage() {
  return <AppShell><Agents /></AppShell>;
}
