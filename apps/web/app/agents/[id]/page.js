"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Nav, api, cardStyle, fieldStyle, pageStyle } from "../../shell";

export default function AgentDetailPage() {
  const router = useRouter();
  const params = useParams();
  const agentId = params.id;
  const [me, setMe] = useState(null);
  const [agent, setAgent] = useState(null);
  const [runs, setRuns] = useState([]);
  const [results, setResults] = useState([]);
  const [name, setName] = useState("");
  const [task, setTask] = useState("");
  const [keywords, setKeywords] = useState("");
  const [exclude, setExclude] = useState("");
  const [cadence, setCadence] = useState("manual");
  const [error, setError] = useState("");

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
    const [agentResult, runResult, resultResult] = await Promise.all([
      api(`/api/v1/agents/${agentId}`),
      api(`/api/v1/agents/${agentId}/runs`),
      api(`/api/v1/agents/${agentId}/results`),
    ]);
    if (!agentResult.response.ok) {
      setError(agentResult.body?.error?.message || "That agent was not found.");
      return;
    }
    const row = agentResult.body;
    setAgent(row);
    setName(row.name || "");
    setTask(row.task || "");
    setKeywords((row.filters?.keywords || []).join(", "));
    setExclude((row.filters?.exclude || []).join(", "));
    setCadence(row.cadence || "manual");
    setRuns(runResult.body.items || []);
    setResults(resultResult.body.items || []);
  }

  useEffect(() => {
    load();
  }, [agentId]);

  async function onSave(event) {
    event.preventDefault();
    setError("");
    const filters = {};
    if (keywords.trim()) filters.keywords = keywords.split(",").map((part) => part.trim()).filter(Boolean);
    if (exclude.trim()) filters.exclude = exclude.split(",").map((part) => part.trim()).filter(Boolean);
    const result = await api(`/api/v1/agents/${agentId}`, {
      method: "PATCH",
      body: JSON.stringify({ name, task, filters, cadence }),
    });
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The agent could not be saved.");
      return;
    }
    await load();
  }

  async function onRun() {
    setError("");
    const result = await api(`/api/v1/agents/${agentId}/run`, { method: "POST", body: "{}" });
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The search could not run.");
      return;
    }
    await load();
  }

  async function onState(path) {
    setError("");
    const result = await api(`/api/v1/agents/${agentId}/${path}`, { method: "POST", body: "{}" });
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The agent could not be updated.");
      return;
    }
    await load();
  }

  async function onDelete() {
    if (!window.confirm("Delete this agent and its saved results?")) return;
    const result = await api(`/api/v1/agents/${agentId}`, { method: "DELETE" });
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The agent could not be deleted.");
      return;
    }
    router.push("/agents");
  }

  return (
    <main style={pageStyle}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>{agent ? agent.name : "Agent"}</h1>
      <Nav me={me} />
      {error ? <p>{error}</p> : null}
      {agent ? (
        <section style={cardStyle}>
          <p>
            {agent.state} · {agent.availability === "demo" ? "Demo fixtures" : agent.availability} · next run{" "}
            {agent.next_run_at || "not scheduled"} UTC
          </p>
          <form onSubmit={onSave}>
            <label>
              Name
              <input value={name} onChange={(event) => setName(event.target.value)} style={fieldStyle} />
            </label>
            <label>
              Instructions
              <textarea value={task} onChange={(event) => setTask(event.target.value)} rows={3} style={fieldStyle} />
            </label>
            <label>
              Keywords
              <input value={keywords} onChange={(event) => setKeywords(event.target.value)} style={fieldStyle} />
            </label>
            <label>
              Exclusions
              <input value={exclude} onChange={(event) => setExclude(event.target.value)} style={fieldStyle} />
            </label>
            <label>
              Schedule
              <select value={cadence} onChange={(event) => setCadence(event.target.value)} style={fieldStyle}>
                <option value="manual">Manual</option>
                <option value="hourly">Hourly</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </select>
            </label>
            <p>Saving a schedule uses UTC. The worker runs it while this page is closed.</p>
            <button type="submit" style={{ padding: "8px 16px" }}>Save</button>
          </form>
          <p>
            <button type="button" onClick={onRun} style={{ padding: "8px 16px" }}>Run search</button>{" "}
            {agent.state === "active" ? (
              <button type="button" onClick={() => onState("pause")} style={{ padding: "8px 16px" }}>Pause</button>
            ) : (
              <button type="button" onClick={() => onState("resume")} style={{ padding: "8px 16px" }}>Resume</button>
            )}{" "}
            <button type="button" onClick={onDelete} style={{ padding: "8px 16px" }}>Delete</button>
          </p>
        </section>
      ) : null}
      <section style={cardStyle}>
        <h2>Results</h2>
        <p>Demo fixtures from the mock source. These are not live listings.</p>
        {results.length === 0 ? <p>No results yet.</p> : null}
        {results.map((item) => (
          <p key={item.id}>
            <a href={item.url}>{item.title}</a> · {item.status} · relevance {item.relevance} · {item.freshness}
            <br />
            {item.summary}
          </p>
        ))}
      </section>
      <section style={cardStyle}>
        <h2>Runs</h2>
        {runs.length === 0 ? <p>No runs yet.</p> : null}
        <ul>
          {runs.map((run) => (
            <li key={run.id}>
              {run.status} · {run.started_at} UTC{run.error_message ? ` · ${run.error_message}` : ""}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
