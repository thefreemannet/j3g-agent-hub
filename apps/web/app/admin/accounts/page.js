"use client";

import { useEffect, useState } from "react";
import { AppShell, api, useHub } from "../../shell";
import { Alert, StatusBadge, formatUtc } from "../../ui";

function money(cents) {
  return `$${(Number(cents || 0) / 100).toFixed(2)}`;
}

function Accounts() {
  const { me } = useHub();
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [pendingId, setPendingId] = useState("");

  async function load() {
    const result = await api("/api/v1/admin/accounts");
    if (result.response.status === 401) return;
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The accounts could not be loaded.");
      return;
    }
    setItems(result.body.items || []);
  }

  useEffect(() => { if (me) load(); }, [me]);

  async function review(id, status) {
    setError("");
    setPendingId(id + status);
    const result = await api(`/api/v1/admin/accounts/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ status }),
    });
    setPendingId("");
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The account could not be updated.");
      return;
    }
    await load();
  }

  if (me && me.platform_role !== "platform_admin") {
    return <Alert>An administrator account is required.</Alert>;
  }

  const pending = items.filter((item) => item.account_status === "pending");

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">Accounts</p>
          <h1>Account approval</h1>
          <p className="lede">New accounts wait here until you approve them. Usage is counted per account.</p>
        </div>
      </header>
      {error ? <Alert>{error}</Alert> : null}
      <section className="panel" style={{ marginBottom: 24 }}>
        <h2>Waiting for approval</h2>
        {pending.length === 0 ? <p className="help">No accounts are waiting.</p> : null}
        {pending.map((item) => (
          <div className="spread" key={item.id} style={{ padding: "12px 0", borderBottom: "1px solid var(--border)" }}>
            <div>
              <strong>{item.display_name}</strong>
              <div className="help">{item.email}</div>
            </div>
            <div className="row">
              <button type="button" className="btn btn-primary" disabled={pendingId === item.id + "approved"} onClick={() => review(item.id, "approved")}>Approve</button>
              <button type="button" className="btn btn-danger" disabled={pendingId === item.id + "rejected"} onClick={() => review(item.id, "rejected")}>Reject</button>
            </div>
          </div>
        ))}
      </section>
      <section className="panel table-wrap">
        <h2>Usage</h2>
        <table>
          <thead>
            <tr>
              {["Account", "Status", "Agents", "Runs", "Tokens in", "Tokens out", "Recorded fees", "Last sign-in"].map((label) => <th key={label}>{label}</th>)}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td>{item.username || item.display_name}<div className="help">{item.email}</div></td>
                <td><StatusBadge state={item.account_status} /></td>
                <td className="nums">{item.agents}</td>
                <td className="nums">{item.runs}</td>
                <td className="nums">{item.input_tokens}</td>
                <td className="nums">{item.output_tokens}</td>
                <td className="nums">{money(item.fee_cents)}</td>
                <td className="nums">{item.last_seen ? formatUtc(item.last_seen) : "none"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}

export default function AccountsPage() {
  return <AppShell><Accounts /></AppShell>;
}
