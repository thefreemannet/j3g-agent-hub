"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { AppShell, api } from "../../shell";
import { Alert, ConfirmDialog, Freshness, ScheduleSelect, StatusBadge, formatUtc } from "../../ui";
import { taskExample } from "../../task-examples";

const TRAVEL = new Set(["travel-watch", "hotel-finder", "travel-requirements", "vacation-packages"]);

function AgentDetail() {
  const router = useRouter();
  const params = useParams();
  const agentId = params.id;
  const [agent, setAgent] = useState(null);
  const [runs, setRuns] = useState([]);
  const [results, setResults] = useState([]);
  const [name, setName] = useState("");
  const [task, setTask] = useState("");
  const [keywords, setKeywords] = useState("");
  const [exclude, setExclude] = useState("");
  const [cadence, setCadence] = useState("manual");
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [departOn, setDepartOn] = useState("");
  const [returnOn, setReturnOn] = useState("");
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [pending, setPending] = useState("");
  const [confirming, setConfirming] = useState(false);

  async function load() {
    if (!agentId || agentId === "undefined") return;
    const [agentResult, runResult, resultResult] = await Promise.all([
      api(`/api/v1/agents/${agentId}`),
      api(`/api/v1/agents/${agentId}/runs`),
      api(`/api/v1/agents/${agentId}/results`),
    ]);
    if (agentResult.response.status === 401) {
      router.push("/login");
      return;
    }
    if (!agentResult.response.ok) {
      setError(agentResult.body?.error?.message || "That agent was not found.");
      return;
    }
    setError("");
    const row = agentResult.body;
    setAgent(row);
    setName(row.name || "");
    setTask(row.task || "");
    setKeywords((row.filters?.keywords || []).join(", "));
    setExclude((row.filters?.exclude || []).join(", "));
    setOrigin(row.filters?.origin || "");
    setDestination(row.filters?.destination || "");
    setDepartOn(row.filters?.depart_on || "");
    setReturnOn(row.filters?.return_on || "");
    setCadence(row.cadence || "manual");
    setRuns(runResult.body.items || []);
    setResults(resultResult.body.items || []);
  }

  useEffect(() => { load(); }, [agentId]);

  const travel = TRAVEL.has(agent?.template_slug) || TRAVEL.has(agent?.agent_type);
  const example = taskExample(agent?.template_slug || agent?.agent_type);

  function filters() {
    const next = {};
    if (keywords.trim()) next.keywords = keywords.split(",").map((part) => part.trim()).filter(Boolean);
    if (exclude.trim()) next.exclude = exclude.split(",").map((part) => part.trim()).filter(Boolean);
    if (travel) {
      if (origin.trim()) next.origin = origin.trim();
      if (destination.trim()) next.destination = destination.trim();
      if (departOn) next.depart_on = departOn;
      if (returnOn) next.return_on = returnOn;
    }
    return next;
  }

  function validate() {
    if (!name.trim()) return "Enter an agent name.";
    if (travel) {
      if (!origin.trim() || !destination.trim() || !departOn) return "Enter the origin, destination, and depart date.";
    } else if (!task.trim()) {
      return "Write one sentence about what to look for.";
    }
    return "";
  }

  async function saveAgent() {
    return api(`/api/v1/agents/${agentId}`, {
      method: "PATCH",
      body: JSON.stringify({ name, task, filters: filters(), cadence }),
    });
  }

  async function onSave(event) {
    event.preventDefault();
    const problem = validate();
    if (problem) { setError(problem); return; }
    setError("");
    setPending("save");
    const result = await saveAgent();
    setPending("");
    if (!result.response.ok) { setError(result.body?.error?.message || "The agent could not be saved."); return; }
    setToast("Changes saved.");
    await load();
  }

  async function onRun() {
    const problem = validate();
    if (problem) { setError(problem); return; }
    if (agent?.state !== "active") { setError("Resume the agent before running it."); return; }
    setError("");
    setPending("run");
    const saved = await saveAgent();
    if (!saved.response.ok) {
      setPending("");
      setError(saved.body?.error?.message || "The agent could not be saved.");
      return;
    }
    const result = await api(`/api/v1/agents/${agentId}/run`, { method: "POST", body: "{}" });
    setPending("");
    if (!result.response.ok) { setError(result.body?.error?.message || "The search could not run."); return; }
    setToast("Search finished.");
    await load();
  }

  async function onState(path) {
    setPending(path);
    const result = await api(`/api/v1/agents/${agentId}/${path}`, { method: "POST", body: "{}" });
    setPending("");
    if (!result.response.ok) { setError(result.body?.error?.message || "The agent could not be updated."); return; }
    setToast(path === "pause" ? "Agent paused." : "Agent resumed.");
    await load();
  }

  async function onDelete() {
    setPending("delete");
    const result = await api(`/api/v1/agents/${agentId}`, { method: "DELETE" });
    setPending("");
    if (!result.response.ok) { setError(result.body?.error?.message || "The agent could not be deleted."); setConfirming(false); return; }
    router.push("/agents");
  }

  const matches = results.filter((item) => item.status === "match" && !item.demo);
  const leftOut = results.filter((item) => item.status !== "match").length;
  const paused = agent?.state !== "active";

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">{agent?.template_slug || "Agent"}</p>
          <h1>{agent ? agent.name : "Agent"}</h1>
          <p className="lede">{agent && task.trim() === (agent.task || "").trim() ? agent.understood : "Save to apply this request."}</p>
        </div>
        {agent ? <StatusBadge state={agent.state} /> : null}
      </header>
      {error ? <Alert>{error}</Alert> : null}
      {!agent && !error ? <div className="skeleton" /> : null}
      {agent ? (
        <div className="split">
          <form className="panel" onSubmit={onSave}>
            <h2>Request</h2>
            <label className="field">
              <span>Agent name</span>
              <input value={name} onChange={(event) => setName(event.target.value)} />
            </label>
            {travel ? (
              <>
                <label className="field">
                  <span>Origin</span>
                  <input value={origin} onChange={(event) => setOrigin(event.target.value)} placeholder="Miami" />
                </label>
                <label className="field">
                  <span>Destination</span>
                  <input value={destination} onChange={(event) => setDestination(event.target.value)} placeholder="Arizona" />
                </label>
                <label className="field">
                  <span>Depart</span>
                  <input type="date" value={departOn} onChange={(event) => setDepartOn(event.target.value)} />
                </label>
                <label className="field">
                  <span>Return, optional</span>
                  <input type="date" value={returnOn} onChange={(event) => setReturnOn(event.target.value)} />
                  <span className="help">Leave the return empty for a one-way trip. The result link opens this route and these dates.</span>
                </label>
              </>
            ) : null}
            <label className="field">
              <span>What to look for</span>
              <textarea value={task} onChange={(event) => setTask(event.target.value)} placeholder={example.placeholder} aria-describedby="detail-task-help" />
              <span className="help" id="detail-task-help">Example: {example.placeholder}. {example.help}</span>
            </label>
            <label className="field">
              <span>Must mention, optional</span>
              <input value={keywords} onChange={(event) => setKeywords(event.target.value)} aria-describedby="detail-mention-help" />
              <span className="help" id="detail-mention-help">Comma-separated words. If filled in, these replace the words taken from the sentence.</span>
            </label>
            <label className="field">
              <span>Skip, optional</span>
              <input value={exclude} onChange={(event) => setExclude(event.target.value)} aria-describedby="detail-skip-help" />
              <span className="help" id="detail-skip-help">A result is dropped when it contains any of these words.</span>
            </label>
            <label className="field">
              <span>Schedule</span>
              <ScheduleSelect value={cadence} onChange={setCadence} />
              <span className="help">Saved in UTC. The worker runs hourly, daily, and weekly agents while this page is closed.</span>
            </label>
            <div className="row">
              <button className="btn btn-secondary" type="submit" disabled={pending === "save"}>{pending === "save" ? "Saving" : "Save changes"}</button>
              <button className="btn btn-primary" type="button" disabled={paused || pending === "run"} title={paused ? "Resume the agent before running it." : "Save, then run"} onClick={onRun}>
                {pending === "run" ? "Running" : "Run search"}
              </button>
              {paused ? (
                <button className="btn btn-ghost" type="button" disabled={pending === "resume"} onClick={() => onState("resume")}>Resume</button>
              ) : (
                <button className="btn btn-ghost" type="button" disabled={pending === "pause"} onClick={() => onState("pause")}>Pause</button>
              )}
              <button className="btn btn-danger" type="button" onClick={() => setConfirming(true)}>Delete</button>
            </div>
          </form>
          <section className="panel">
            <h2>Saved results</h2>
            <p className="help">Pages from a public web search for this request. Open a link to read it. This agent does not book or buy.</p>
            {matches.length === 0 ? <p style={{ marginTop: 12 }}>No web page is saved yet. Run search to look this up.</p> : null}
            {matches.map((item) => (
              <article className="result" key={item.id} style={{ marginTop: 14 }}>
                <a href={item.url} target="_blank" rel="noreferrer">{item.title}</a>
                <p>{item.summary}</p>
                <p className="help">
                  {item.demo ? <span className="badge">Demo fixture</span> : <span className="badge badge-cyan">Web</span>}{" "}
                  <Freshness value={item.freshness} />{" "}
                  <span className="nums">relevance {item.relevance}</span>
                  {" · "}source {item.source}
                  {item.retrieved_at ? ` · retrieved ${formatUtc(item.retrieved_at)}` : ""}
                </p>
              </article>
            ))}
            {leftOut ? <p className="help" style={{ marginTop: 12 }}>{leftOut} demo items did not fit this request, so they are not listed.</p> : null}
          </section>
        </div>
      ) : null}
      {agent ? (
        <section className="panel" style={{ marginTop: 24 }}>
          <h2>Run history</h2>
          <p className="help">Status and time for each run. Review notes are stored with the run and are not included in this list.</p>
          {runs.length === 0 ? <p>No runs yet.</p> : null}
          <div className="table-wrap">
            <table>
              <thead><tr><th>Started</th><th>Finished</th><th>Status</th><th>Detail</th></tr></thead>
              <tbody>
                {runs.map((run) => (
                  <tr key={run.id}>
                    <td className="nums">{formatUtc(run.started_at)}</td>
                    <td className="nums">{run.finished_at ? formatUtc(run.finished_at) : "—"}</td>
                    <td><StatusBadge state={run.status} /></td>
                    <td>{run.error_message || (run.demo ? "Demo source" : "")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
      {confirming ? (
        <ConfirmDialog title="Delete this agent?" body="This also removes its saved results." confirmLabel="Delete agent" pending={pending === "delete"} onCancel={() => setConfirming(false)} onConfirm={onDelete} />
      ) : null}
      {toast ? <div className="toast" role="status">{toast}</div> : null}
    </>
  );
}

export default function AgentDetailPage() {
  return <AppShell><AgentDetail /></AppShell>;
}
