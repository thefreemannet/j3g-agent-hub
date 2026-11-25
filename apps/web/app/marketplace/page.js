"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell, api } from "../shell";
import { Alert, Icon, ScheduleSelect, categoryIcon } from "../ui";

function Marketplace() {
  const router = useRouter();
  const [categories, setCategories] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [templateSlug, setTemplateSlug] = useState("");
  const [name, setName] = useState("");
  const [task, setTask] = useState("");
  const [keywords, setKeywords] = useState("");
  const [exclude, setExclude] = useState("");
  const [cadence, setCadence] = useState("manual");
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [pending, setPending] = useState(false);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    async function load() {
      const templateResult = await api("/api/v1/agent-templates");
      const categoryResult = await api("/api/v1/categories");
      setCategories(categoryResult.body.items || []);
      setTemplates(templateResult.body.items || []);
      if (!templateResult.response.ok || !(templateResult.body.items || []).length) {
        setError(templateResult.body?.error?.message || "The template list could not be loaded.");
      }
      setLoaded(true);
    }
    load();
  }, []);

  const names = useMemo(() => {
    const map = {};
    categories.forEach((item) => { map[item.slug] = item.name; });
    return map;
  }, [categories]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return templates.filter((item) => {
      if (category !== "all" && item.category_slug !== category) return false;
      if (!needle) return true;
      return `${item.name} ${item.description} ${names[item.category_slug] || ""}`.toLowerCase().includes(needle);
    });
  }, [templates, query, category, names]);

  const selected = templates.find((item) => item.slug === templateSlug) || null;

  async function onCreate(event) {
    event.preventDefault();
    const next = {};
    if (!templateSlug) next.template = "Choose a template.";
    if (!name.trim()) next.name = "Enter an agent name.";
    if (!task.trim()) next.task = "Write one sentence about what to look for.";
    setFieldErrors(next);
    if (Object.keys(next).length) return;
    setError("");
    setPending(true);
    const filters = {};
    if (keywords.trim()) filters.keywords = keywords.split(",").map((part) => part.trim()).filter(Boolean);
    if (exclude.trim()) filters.exclude = exclude.split(",").map((part) => part.trim()).filter(Boolean);
    const result = await api("/api/v1/agents", {
      method: "POST",
      body: JSON.stringify({ template_slug: templateSlug, name, task, filters, cadence }),
    });
    setPending(false);
    if (result.response.status === 401) {
      router.push("/login");
      return;
    }
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The agent could not be created.");
      return;
    }
    router.push(`/agents/${result.body.id}`);
  }

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">Marketplace / Create agent</p>
          <h1>Find your next agent.</h1>
          <p className="lede">{loaded ? `${templates.length} templates. ${categories.length} categories. One sentence to get started.` : "Loading the catalog."}</p>
        </div>
      </header>
      {error ? <Alert>{error}</Alert> : null}
      <div className="market">
        <section>
          <div className="row" style={{ marginBottom: 16 }}>
            <label className="search" style={{ flex: 1 }}>
              <span className="sr-only">Search templates</span>
              <Icon name="search" />
              <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search templates" aria-label="Search templates" />
            </label>
            <label>
              <span className="sr-only">Category</span>
              <select aria-label="Category" value={category} onChange={(event) => setCategory(event.target.value)}>
                <option value="all">All categories</option>
                {categories.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
              </select>
            </label>
          </div>
          {!loaded ? <div className="skeleton" /> : null}
          {loaded && visible.length === 0 ? <p className="help">No template matches that search.</p> : null}
          <div className="cards">
            {visible.map((item) => (
              <button key={item.slug} type="button" className={item.slug === templateSlug ? "template-card selected" : "template-card"} onClick={() => setTemplateSlug(item.slug)} aria-pressed={item.slug === templateSlug}>
                <Icon name={categoryIcon(item.category_slug)} />
                <h3>{item.name}</h3>
                <p>{item.description}</p>
                <span className="row">
                  <span className="badge badge-cyan">{names[item.category_slug] || item.category_slug}</span>
                  <span className="badge">Demo template</span>
                </span>
              </button>
            ))}
          </div>
        </section>
        <form className="panel market-form" onSubmit={onCreate}>
          <h2>Create your agent</h2>
          <p className="help" style={{ margin: "8px 0 16px" }}>{selected ? selected.name : "Select a template."}</p>
          {fieldErrors.template ? <p className="error-text" id="template-error">{fieldErrors.template}</p> : null}
          <label className="field">
            <span>Agent name</span>
            <input value={name} onChange={(event) => setName(event.target.value)} aria-invalid={Boolean(fieldErrors.name)} aria-describedby={fieldErrors.name ? "name-error" : undefined} />
            {fieldErrors.name ? <span className="error-text" id="name-error">{fieldErrors.name}</span> : null}
          </label>
          <label className="field">
            <span>What to look for</span>
            <textarea value={task} onChange={(event) => setTask(event.target.value)} placeholder="Flight under 300 from Miami to Arizona" aria-invalid={Boolean(fieldErrors.task)} aria-describedby="task-help" />
            <span className="help" id="task-help">Describe the topic in one sentence. “Under 300” sets a top price. “From Miami to Arizona” sets a route.</span>
            {fieldErrors.task ? <span className="error-text">{fieldErrors.task}</span> : null}
          </label>
          <label className="field">
            <span>Must mention, optional</span>
            <input value={keywords} onChange={(event) => setKeywords(event.target.value)} aria-describedby="mention-help" />
            <span className="help" id="mention-help">Comma-separated words that must appear. Leave blank to use the words in the sentence.</span>
          </label>
          <label className="field">
            <span>Skip, optional</span>
            <input value={exclude} onChange={(event) => setExclude(event.target.value)} aria-describedby="skip-help" />
            <span className="help" id="skip-help">Comma-separated words. A result is dropped when it contains any of them.</span>
          </label>
          <label className="field">
            <span>Schedule</span>
            <ScheduleSelect value={cadence} onChange={setCadence} />
            <span className="help">Manual, hourly, daily, or weekly. The shortest schedule is one hour, in UTC.</span>
          </label>
          <button className="btn btn-primary" type="submit" disabled={pending} style={{ width: "100%" }}>{pending ? "Creating" : "Create agent"}</button>
          <p className="help" style={{ marginTop: 12 }}><Icon name="info" size={14} /> Demo results only. Agents cannot apply, buy, or book.</p>
        </form>
      </div>
    </>
  );
}

export default function MarketplacePage() {
  return <AppShell><Marketplace /></AppShell>;
}
