"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell, api, useHub } from "../shell";
import { Alert, EmptyState, Icon, StatusBadge, cadenceLabel, formatUtc } from "../ui";

function Overview() {
  const { refreshUnread } = useHub();
  const [agents, setAgents] = useState([]);
  const [notes, setNotes] = useState([]);
  const [usage, setUsage] = useState(null);
  const [limit, setLimit] = useState(null);
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      const [agentResult, noteResult, usageResult, policyResult] = await Promise.all([
        api("/api/v1/agents"),
        api("/api/v1/notifications"),
        api("/api/v1/usage"),
        api("/api/v1/agent-policies"),
      ]);
      if (!active) return;
      if (!agentResult.response.ok) setError(agentResult.body?.error?.message || "The overview could not be loaded.");
      const items = agentResult.body.items || [];
      setAgents(items);
      setNotes(noteResult.body.items || []);
      setUsage(usageResult.response.ok ? usageResult.body : null);
      setLimit(policyResult.response.ok ? policyResult.body.max_active_agents : null);
      const detail = await Promise.all(items.map(async (agent) => {
        const runs = await api(`/api/v1/agents/${agent.id}/runs`);
        const results = await api(`/api/v1/agents/${agent.id}/results`);
        return {
          id: agent.id,
          lastRun: runs.body.items?.[0]?.started_at || null,
          matches: (results.body.items || []).filter((item) => item.status === "match").length,
          recent: (results.body.items || []).filter((item) => item.status === "match").slice(0, 1),
        };
      }));
      if (active) setRows(detail);
      refreshUnread();
    }
    load();
    return () => {
      active = false;
    };
  }, [refreshUnread]);

  const activeCount = agents.filter((agent) => agent.state === "active").length;
  const unread = notes.filter((note) => !note.read).length;
  const scheduled = agents.filter((agent) => agent.next_run_at).sort((a, b) => a.next_run_at.localeCompare(b.next_run_at));
  const next = scheduled[0];
  const recent = rows.flatMap((row) => row.recent.map((item) => ({ ...item, agentId: row.id, agentName: agents.find((agent) => agent.id === row.id)?.name })));

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">Overview</p>
          <h1>Your agents. On watch.</h1>
          <p className="lede">Independent watchers in this workspace. Times on this page are UTC.</p>
        </div>
        <Link className="btn btn-primary" href="/marketplace"><Icon name="plus" /> Create agent</Link>
      </header>
      {error ? <Alert>{error}</Alert> : null}
      <section className="grid-stats" aria-label="Workspace summary">
        <article className="panel">
          <div className="stat-label"><Icon name="bot" /> Active agents</div>
          <p className="stat-value nums">{limit == null ? activeCount : `${activeCount}/${limit}`}</p>
        </article>
        <article className="panel">
          <div className="stat-label"><Icon name="bell" /> Unread notices</div>
          <p className="stat-value nums">{unread}</p>
        </article>
        <article className="panel">
          <div className="stat-label"><Icon name="calendar" /> Next run</div>
          <p className="stat-value" style={{ fontSize: 18 }}>{next ? formatUtc(next.next_run_at) : "None"}</p>
          {next ? <p className="stat-note">{next.name}</p> : null}
        </article>
        <article className="panel">
          <div className="stat-label"><Icon name="layers" /> Mock usage</div>
          <p className="stat-value nums">{usage ? usage.runs : "—"}</p>
          <p className="stat-note">{usage ? `${usage.input_tokens} tokens in · ${usage.fee_cents} cents` : "Usage unavailable"}</p>
        </article>
      </section>
      {agents.length === 0 ? (
        <section className="panel">
          <EmptyState title="No agents yet" action={<Link className="btn btn-primary" href="/marketplace">Create agent</Link>}>
            Create an agent from a template and write one sentence about what it should watch.
          </EmptyState>
        </section>
      ) : (
        <div className="split">
          <section className="panel">
            <h2>Agent activity</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Agent</th><th>Schedule</th><th>Last run</th><th>Next run</th><th>Matches</th><th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {agents.map((agent) => {
                    const extra = rows.find((row) => row.id === agent.id);
                    return (
                      <tr key={agent.id}>
                        <td><Link href={`/agents/${agent.id}`}>{agent.name}</Link><div className="stat-note">{agent.template_slug}</div></td>
                        <td>{cadenceLabel(agent.cadence)}</td>
                        <td className="nums">{extra?.lastRun ? formatUtc(extra.lastRun) : "No run yet"}</td>
                        <td className="nums">{agent.next_run_at ? formatUtc(agent.next_run_at) : "Not scheduled"}</td>
                        <td className="nums">{extra ? extra.matches : "—"}</td>
                        <td><StatusBadge state={agent.state} /></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
          <section className="panel">
            <h2>Recent matches</h2>
            {recent.length === 0 ? <p className="help">No matching demo results yet.</p> : null}
            {recent.slice(0, 5).map((item) => (
              <article className="result" key={item.id} style={{ marginTop: 14 }}>
                <Link href={`/agents/${item.agentId}`}>{item.title}</Link>
                <p className="help">{item.agentName} · {item.freshness} · relevance {item.relevance}</p>
                <p>{item.summary}</p>
              </article>
            ))}
            <p className="help" style={{ marginTop: 12 }}>Relevance is the share of criteria that passed, not a probability. Results are demo fixtures.</p>
          </section>
        </div>
      )}
    </>
  );
}

export default function DashboardPage() {
  return <AppShell><Overview /></AppShell>;
}
