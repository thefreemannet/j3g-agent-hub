"use client";

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const method = (options.method || "GET").toUpperCase();
  if (options.body) {
    headers["Content-Type"] = "application/json";
  }
  if (method !== "GET" && method !== "HEAD") {
    const csrf = sessionStorage.getItem("agent_hub_csrf") || "";
    if (csrf) {
      headers["X-CSRF-Token"] = csrf;
    }
  }
  const response = await fetch(path, { ...options, headers, credentials: "include" });
  const body = await response.json().catch(() => ({}));
  return { response, body };
}

export function Nav({ me }) {
  return (
    <p>
      <a href="/dashboard">Overview</a>
      {" · "}
      <a href="/marketplace">Marketplace</a>
      {" · "}
      <a href="/agents">My agents</a>
      {" · "}
      <a href="/notifications">Notifications</a>
      {" · "}
      <a href="/workspace">Workspace</a>
      {" · "}
      <a href="/account">Account</a>
      {me?.platform_role === "platform_admin" ? (
        <>
          {" · "}
          <a href="/admin/accounts">Accounts</a>
        </>
      ) : null}
    </p>
  );
}

export const pageStyle = { maxWidth: 960, margin: "0 auto", padding: "32px 20px" };
export const cardStyle = { marginTop: 16, padding: 16, background: "#fff", border: "1px solid #d9d3c7" };
export const fieldStyle = { display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" };
