"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Nav, api, pageStyle } from "../shell";

export default function AgentsPage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [agents, setAgents] = useState([]);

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
      const result = await api("/api/v1/agents");
      setAgents(result.body.items || []);
    }
    load();
  }, [router]);

  return (
    <main style={pageStyle}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>My agents</h1>
      <Nav me={me} />
      <p>
        These agents stay in this workspace. New ones start in the <a href="/marketplace">marketplace</a>.
      </p>
      {agents.length === 0 ? <p>No agents yet.</p> : null}
      <ul>
        {agents.map((agent) => (
          <li key={agent.id} style={{ marginBottom: 12 }}>
            <a href={`/agents/${agent.id}`}>{agent.name}</a> · {agent.agent_type} · {agent.state} · {agent.cadence}
            {agent.next_run_at ? ` · next ${agent.next_run_at} UTC` : ""}
          </li>
        ))}
      </ul>
    </main>
  );
}
