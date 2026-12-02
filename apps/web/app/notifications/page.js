"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell, api, useHub } from "../shell";
import { Alert, Icon, dayGroup } from "../ui";

function Notifications() {
  const { refreshUnread } = useHub();
  const [items, setItems] = useState([]);
  const [prefs, setPrefs] = useState(null);
  const [filter, setFilter] = useState("all");
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [pending, setPending] = useState(false);
  const [closedDays, setClosedDays] = useState(() => new Set());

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
    const stamp = item.created_at ? new Date(item.created_at) : null;
    const key = stamp && !Number.isNaN(stamp.getTime()) ? stamp.toISOString().slice(0, 10) : "earlier";
    const label = dayGroup(item.created_at);
    const group = groups.find((entry) => entry.key === key);
    if (group) group.items.push(item);
    else groups.push({ key, label, items: [item] });
  });
  const unread = items.filter((item) => !item.read).length;

  function dayFace(key) {
    if (key === "earlier") return { day: "—", month: "EARLIER", week: "" };
    const date = new Date(`${key}T00:00:00Z`);
    return {
      day: new Intl.DateTimeFormat("en", { day: "2-digit", timeZone: "UTC" }).format(date),
      month: new Intl.DateTimeFormat("en", { month: "short", timeZone: "UTC" }).format(date).toUpperCase(),
      week: new Intl.DateTimeFormat("en", { weekday: "short", timeZone: "UTC" }).format(date),
    };
  }

  function clock(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "";
    return new Intl.DateTimeFormat("en", { hour: "numeric", minute: "2-digit", timeZone: "UTC", hourCycle: "h23" }).format(date);
  }

  function toggleDay(key) {
    setClosedDays((current) => {
      const next = new Set(current);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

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
          {groups.length > 0 ? (
            <div className="row" style={{ marginTop: 12 }}>
              <button type="button" className="btn btn-ghost" onClick={() => setClosedDays(new Set())}>Expand all</button>
              <button type="button" className="btn btn-ghost" onClick={() => setClosedDays(new Set(groups.map((group) => group.key)))}>Collapse all</button>
            </div>
          ) : null}
          <div className="day-board">
            {groups.map((group) => {
              const face = dayFace(group.key);
              const unreadInDay = group.items.filter((item) => !item.read).length;
              const share = Math.round((unreadInDay / group.items.length) * 100);
              const open = !closedDays.has(group.key);
              return (
                <section className={open ? "day-card" : "day-card shut"} key={group.key}>
                  <div className="day-stamp">
                    <button type="button" className="day-badge" aria-expanded={open} aria-label={`${open ? "Collapse" : "Expand"} ${group.label}`} onClick={() => toggleDay(group.key)}>
                      <span>{face.month}</span>
                      <strong className="nums">{face.day}</strong>
                      <span>{face.week}</span>
                    </button>
                  </div>
                  <div className="day-sheet">
                    <div className="day-sheet-head">
                      <h2>{group.label}</h2>
                      <p className="help">{group.items.length} {group.items.length === 1 ? "notice" : "notices"}{unreadInDay ? ` · ${unreadInDay} unread` : ""}</p>
                      <button type="button" className="btn btn-ghost" aria-expanded={open} onClick={() => toggleDay(group.key)}>{open ? "Collapse" : "Expand"}</button>
                    </div>
                    <div className="day-meter" title={`${unreadInDay} unread`}><span style={{ width: `${share}%` }} /></div>
                    {open ? <div className="note-grid">
                      {group.items.map((item) => (
                        <article className={item.read ? "note-card" : "note-card unread"} key={item.id}>
                          <p className="note-card-time nums">{clock(item.created_at)} UTC {item.demo ? <span className="badge badge-mint">Demo fixture</span> : null}</p>
                          <strong>{item.title}</strong>
                          <p>{item.body}</p>
                          <div className="note-card-actions">
                            {item.agent_id ? <Link href={`/agents/${item.agent_id}`}>View agent</Link> : null}
                            {item.read ? null : <button type="button" className="btn btn-ghost" onClick={() => mark(item.id)}>Mark read</button>}
                          </div>
                        </article>
                      ))}
                    </div> : null}
                  </div>
                </section>
              );
            })}
          </div>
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
