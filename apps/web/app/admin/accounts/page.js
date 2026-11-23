"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

function money(cents) {
  return `$${(Number(cents || 0) / 100).toFixed(2)}`;
}

export default function AccountsPage() {
  const router = useRouter();
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  async function load() {
    const response = await fetch("/api/v1/admin/accounts", { credentials: "include" });
    if (response.status === 401) {
      router.push("/login");
      return;
    }
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      setError(body?.error?.message || "The accounts could not be loaded.");
      return;
    }
    setItems(body.items || []);
  }

  useEffect(() => {
    fetch("/api/v1/auth/me", { credentials: "include" })
      .then(async (response) => {
        if (response.status === 401) {
          router.push("/login");
          return;
        }
        const body = await response.json();
        if (body.csrf_token) {
          sessionStorage.setItem("agent_hub_csrf", body.csrf_token);
        }
        await load();
      })
      .catch(() => setError("The hub could not be reached."));
  }, []);

  async function review(id, status) {
    setError("");
    const response = await fetch(`/api/v1/admin/accounts/${id}/review`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": sessionStorage.getItem("agent_hub_csrf") || "",
      },
      body: JSON.stringify({ status }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      setError(body?.error?.message || "The account could not be updated.");
      return;
    }
    await load();
  }

  const pending = items.filter((item) => item.account_status === "pending");

  return (
    <main style={{ maxWidth: 980, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Accounts</h1>
      <p>New accounts wait here until you approve them. Usage is counted per account.</p>
      {error ? <p>{error}</p> : null}
      <section style={{ marginTop: 24, padding: 20, background: "#fff", border: "1px solid #d9d3c7" }}>
        <h2 style={{ marginTop: 0, fontSize: 22 }}>Waiting for approval</h2>
        {pending.length === 0 ? <p>No accounts are waiting.</p> : null}
        {pending.map((item) => (
          <p key={item.id}>
            {item.display_name} · {item.email}{" "}
            <button type="button" onClick={() => review(item.id, "approved")} style={{ padding: "4px 10px" }}>
              Approve
            </button>{" "}
            <button type="button" onClick={() => review(item.id, "rejected")} style={{ padding: "4px 10px" }}>
              Reject
            </button>
          </p>
        ))}
      </section>
      <section style={{ marginTop: 24, overflowX: "auto" }}>
        <h2 style={{ fontSize: 22 }}>Usage</h2>
        <table style={{ width: "100%", borderCollapse: "collapse", background: "#fff" }}>
          <thead>
            <tr>
              {["Account", "Status", "Agents", "Runs", "Tokens in", "Tokens out", "Recorded fees", "Last sign-in"].map((label) => (
                <th key={label} style={{ textAlign: "left", borderBottom: "1px solid #d9d3c7", padding: 8 }}>{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.username || item.display_name}<br />{item.email}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.account_status}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.agents}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.runs}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.input_tokens}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.output_tokens}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{money(item.fee_cents)}</td>
                <td style={{ padding: 8, borderBottom: "1px solid #eee" }}>{item.last_seen ? item.last_seen.replace("T", " ").slice(0, 16) : "none"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <p>
        <a href="/agents">Back to agents</a>
      </p>
    </main>
  );
}
