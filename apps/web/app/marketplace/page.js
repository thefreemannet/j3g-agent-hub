"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Nav, api, cardStyle, fieldStyle, pageStyle } from "../shell";

export default function MarketplacePage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [categories, setCategories] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [templateSlug, setTemplateSlug] = useState("");
  const [name, setName] = useState("");
  const [task, setTask] = useState("");
  const [keywords, setKeywords] = useState("");
  const [cadence, setCadence] = useState("manual");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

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
      const templateResult = await api("/api/v1/agent-templates");
      const categoryResult = await api("/api/v1/categories");
      const items = templateResult.body.items || [];
      setCategories(categoryResult.body.items || []);
      setTemplates(items);
      if (!templateResult.response.ok || items.length === 0) {
        setError(templateResult.body?.error?.message || "The template list could not be loaded. Reload the page.");
      }
    }
    load();
  }, [router]);

  const categoryName = useMemo(() => {
    const names = {};
    categories.forEach((item) => {
      names[item.slug] = item.name;
    });
    return names;
  }, [categories]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return templates.filter((item) => {
      if (category !== "all" && item.category_slug !== category) return false;
      if (!needle) return true;
      const label = `${categoryName[item.category_slug] || ""} ${item.name} ${item.description}`;
      return label.toLowerCase().includes(needle);
    });
  }, [templates, query, category, categoryName]);

  const selected = templates.find((item) => item.slug === templateSlug) || null;

  function chooseTemplate(slug) {
    setTemplateSlug(slug);
    setQuery("");
  }

  async function onCreate(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    const filters = {};
    if (keywords.trim()) {
      filters.keywords = keywords.split(",").map((part) => part.trim()).filter(Boolean);
    }
    const result = await api("/api/v1/agents", {
      method: "POST",
      body: JSON.stringify({
        template_slug: templateSlug,
        name,
        task,
        filters,
        cadence,
      }),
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

  const searching = query.trim().length > 0 || category !== "all";

  return (
    <main style={pageStyle}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Marketplace</h1>
      <Nav me={me} />
      <section id="create-agent" style={cardStyle}>
        <h2 style={{ marginTop: 0 }}>Create an agent</h2>
        <ol>
          <li>Search for a template and choose it from the short list.</li>
          <li>Give the agent a name and say what it should watch.</li>
          <li>Press Create agent. The next page is where you run it.</li>
        </ol>
        <p>Every template uses demo fixtures. The agent stays in your workspace and cannot apply, buy, or book.</p>
        <form onSubmit={onCreate}>
          <label>
            Find a template
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Type a name, such as jobs or travel"
              style={fieldStyle}
            />
          </label>
          <label style={{ display: "block", marginTop: 12 }}>
            Category
            <select value={category} onChange={(event) => setCategory(event.target.value)} style={fieldStyle}>
              <option value="all">All</option>
              {categories.map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          {searching ? (
            <div style={{ marginTop: 12, maxHeight: 240, overflow: "auto", border: "1px solid #d9d3c7" }}>
              {visible.length === 0 ? (
                <p style={{ margin: 12 }}>No template matches that search.</p>
              ) : (
                visible.map((item) => (
                  <button
                    key={item.slug}
                    type="button"
                    onClick={() => chooseTemplate(item.slug)}
                    style={{
                      display: "block",
                      width: "100%",
                      textAlign: "left",
                      padding: "10px 12px",
                      border: 0,
                      borderBottom: "1px solid #d9d3c7",
                      background: item.slug === templateSlug ? "#f3efe6" : "#fff",
                      cursor: "pointer",
                    }}
                  >
                    <strong>{item.name}</strong>
                    <span style={{ display: "block", color: "#5c564c" }}>
                      {categoryName[item.category_slug] || "Catalog"}
                    </span>
                  </button>
                ))
              )}
            </div>
          ) : null}
          {selected ? (
            <p>
              <strong>{selected.name}.</strong> {selected.description}
            </p>
          ) : (
            <p>{templates.length ? "Search above, then choose a template." : error || "Loading templates."}</p>
          )}
          <label>
            Agent name
            <input required value={name} onChange={(event) => setName(event.target.value)} placeholder="Example: Morning job watch" style={fieldStyle} />
          </label>
          <label>
            What should it watch?
            <textarea value={task} onChange={(event) => setTask(event.target.value)} rows={3} placeholder="Example: Remote platform roles" style={fieldStyle} />
          </label>
          <label>
            Keywords, separated by commas
            <input value={keywords} onChange={(event) => setKeywords(event.target.value)} style={fieldStyle} />
          </label>
          <label>
            How often
            <select value={cadence} onChange={(event) => setCadence(event.target.value)} style={fieldStyle}>
              <option value="manual">Only when I press Run</option>
              <option value="hourly">Every hour</option>
              <option value="daily">Every day</option>
              <option value="weekly">Every week</option>
            </select>
          </label>
          {error ? <p>{error}</p> : null}
          <button type="submit" disabled={pending || !templateSlug} style={{ marginTop: 8, padding: "8px 16px" }}>
            {pending ? "Creating" : "Create agent"}
          </button>
        </form>
      </section>
    </main>
  );
}
