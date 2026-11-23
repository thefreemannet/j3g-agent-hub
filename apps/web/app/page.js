export const dynamic = "force-dynamic";

export default async function HomePage() {
  const api = process.env.API_INTERNAL_URL || "http://127.0.0.1:8000";
  let health = null;
  let error = "";
  try {
    const response = await fetch(`${api}/health/ready`, { cache: "no-store" });
    health = await response.json();
  } catch (exc) {
    error = exc instanceof Error ? exc.message : "The API could not be reached.";
  }
  const ready = health?.status === "ready";
  return (
    <main style={{ maxWidth: 760, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 42, marginBottom: 8 }}>Private agent workspace</h1>
      <p style={{ lineHeight: 1.5 }}>
        This host is VM 112. Search results shown later from the mock provider are demo fixtures, not live listings.
      </p>
      <p>
        <a href="/login">Sign in</a>
        {" · "}
        <a href="/marketplace">Marketplace</a>
      </p>
      <section style={{ marginTop: 28, padding: 20, background: "#fff", border: "1px solid #d9d3c7" }}>
        <h2 style={{ marginTop: 0, fontSize: 22 }}>Service status</h2>
        {error ? <p>{error}</p> : null}
        {health ? (
          <ul>
            <li>API: {ready ? "ready" : health.status}</li>
            <li>Database: {health.database ? "connected" : "not connected"}</li>
            <li>Redis: {health.redis ? "connected" : "not connected"}</li>
          </ul>
        ) : null}
      </section>
    </main>
  );
}
