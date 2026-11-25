"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell, api, useHub } from "../shell";
import { Alert, Icon, dayGroup, formatUtc } from "../ui";

function Notifications() {
  const { refreshUnread } = useHub();
  const [items, setItems] = useState([]);
  const [prefs, setPrefs] = useState(null);
  const [filter, setFilter] = useState("all");
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [pending, setPending] = useState(false);

  async function load() {
    const [noteResult, prefResult] = await Promise.all([
      api("/api/v1/notifications"),
      api("/api/v1/notification-preferences"),
    ]);
    setItems(noteResult.body.items || []);
    setPrefs(prefResult.response.ok ? prefResult.body : null);
    if (!noteResult.response.ok) setError(noteResult.body?.error?.message || "Notifications could not be loaded.");
    refreshUnread();
  }

  useEffect(() => { load(); }, []);

  async function mark(id) {
    const result = await api(`/api/v1/notifications/${id}/read`, { method: "POST", body: "{}" });
    if (!result.response.ok) { setError(result.body?.error?.message || "The notification could not be marked read."); return; }
    await load();
  }

  async function markAll() {
    setPending(true);
    const unread = items.filter((item) => !item.read);
    for (const item of unread) {
      const result = await api(`/api/v1/notifications/${item.id}/read`, { method: "POST", body: "{}" });
      if (!result.response.ok) {
        setPending(false);
        setError(result.body?.error?.message || "A notification could not be marked read.");
        await load();
        return;
      }
    }
    setPending(false);
    setToast("All notices marked read.");
    await load();
  }

  async function savePref(changes) {
    const result = await api("/api/v1/notification-preferences", { method: "PATCH", body: JSON.stringify(changes) });
    if (!result.response.ok) { setError(result.body?.error?.message || "Preferences could not be saved."); return; }
    setPrefs(result.body);
    setToast("Preferences saved.");
  }

  const shown = items.filter((item) => filter === "all" || !item.read);
  const groups = [];
  shown.forEach((item) => {
    const label = dayGroup(item.created_at);
    const group = groups.find((entry) => entry.label === label);
    if (group) group.items.push(item);
    else groups.push({ label, items: [item] });
  });
  const unread = items.filter((item) => !item.read).length;

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">Notifications</p>
          <h1>Stay in the loop.</h1>
          <p className="lede">New matches from your agents. A repeat match does not create another notice.</p>
        </div>
        {unread > 0 ? <button type="button" className="btn btn-secondary" disabled={pending} onClick={markAll}>{pending ? "Marking" : "Mark all as read"}</button> : null}
      </header>
      {error ? <Alert>{error}</Alert> : null}
      <div className="split">
        <section className="panel">
          <div className="filters tabs" role="tablist" aria-label="Notification filter">
            <button type="button" className="btn btn-secondary" aria-pressed={filter === "all"} onClick={() => setFilter("all")}>All</button>
            <button type="button" className="btn btn-secondary" aria-pressed={filter === "unread"} onClick={() => setFilter("unread")}>Unread ({unread})</button>
          </div>
          {shown.length === 0 ? <p className="empty">No notifications in this view.</p> : null}
          {groups.map((group) => (
            <div key={group.label}>
              <h2 style={{ marginTop: 16 }}>{group.label}</h2>
              {group.items.map((item) => (
                <article className="note-item" key={item.id}>
                  <span className="dot" style={{ marginTop: 8, background: item.read ? "transparent" : "var(--cyan)", border: "1px solid var(--cyan)" }} />
                  <div>
                    <strong>{item.title}</strong> {item.demo ? <span className="badge badge-mint">Demo fixture</span> : null}
                    <p>{item.body}</p>
                    <p className="help nums">{formatUtc(item.created_at)}</p>
                    {item.agent_id ? <Link href={`/agents/${item.agent_id}`}>View agent</Link> : null}
                  </div>
                  {item.read ? null : <button type="button" className="btn btn-ghost" onClick={() => mark(item.id)}>Mark read</button>}
                </article>
              ))}
            </div>
          ))}
        </section>
        <aside className="stack">
          <section className="panel">
            <h2>Delivery preferences</h2>
            <p className="spread" style={{ marginTop: 14 }}><span><Icon name="bell" /> In-app notifications</span><button type="button" className="btn btn-secondary" onClick={() => savePref({ in_app_enabled: !prefs?.in_app_enabled })}>{prefs?.in_app_enabled === false ? "Off" : "On"}</button></p>
            <p className="spread"><span><Icon name="mail" /> Email</span><span className="badge">Not configured</span></p>
            <label className="field" style={{ marginTop: 12 }}>
              <span>Digest</span>
              <select value={prefs?.digest || "immediate"} onChange={(event) => savePref({ digest: event.target.value })}>
                <option value="immediate">Immediate</option>
                <option value="daily">Daily</option>
              </select>
            </label>
            <p className="help">Email delivery is not configured, so no mail is sent. Notices stay in the app.</p>
          </section>
          <Link className="panel" href="/agents" style={{ textDecoration: "none", color: "inherit" }}>
            <h2>Manage your agents</h2>
            <p className="help">Update requests, criteria, and schedules.</p>
          </Link>
        </aside>
      </div>
      {toast ? <div className="toast" role="status">{toast}</div> : null}
    </>
  );
}

export default function NotificationsPage() {
  return <AppShell><Notifications /></AppShell>;
}
