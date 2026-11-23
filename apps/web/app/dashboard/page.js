"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Nav, api, cardStyle, pageStyle } from "../shell";

export default function DashboardPage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [agents, setAgents] = useState([]);
  const [notes, setNotes] = useState([]);
  const [usage, setUsage] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      const session = await api("/api/v1/auth/me");
      if (session.response.status === 401) {
        router.push("/login");
        return;
      }
      if (session.body.csrf_token) {
        sessionStorage.setItem("agent_hub_csrf", session.body.csrf_token);
      }
      setMe(session.body);
      const [agentResult, noteResult, usageResult] = await Promise.all([
        api("/api/v1/agents"),
        api("/api/v1/notifications"),
        api("/api/v1/usage"),
      ]);
      setAgents(agentResult.body.items || []);
      setNotes(noteResult.body.items || []);
      setUsage(usageResult.body || null);
      if (!agentResult.response.ok) {
        setError(agentResult.body?.error?.message || "The overview could not be loaded.");
      }
    }
    load();
  }, [router]);

  const active = agents.filter((agent) => agent.state === "active").length;
  const unread = notes.filter((note) => !note.read).length;
  const nextRun = agents.find((agent) => agent.next_run_at);

  return (
    <main style={pageStyle}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Overview</h1>
      <Nav me={me} />
      {error ? <p>{error}</p> : null}
      <section style={cardStyle}>
        <p>Active agents: {active}</p>
        <p>Unread notifications: {unread}</p>
        <p>Next scheduled run: {nextRun ? `${nextRun.name} · ${nextRun.next_run_at} UTC` : "None"}</p>
        <p>
          Mock model usage: {usage ? `${usage.runs} runs, ${usage.input_tokens} input tokens, ${usage.fee_cents} cents` : "Loading"}
        </p>
        <p>Times on this page are UTC. Demo results are fixtures, not live listings.</p>
      </section>
    </main>
  );
}
