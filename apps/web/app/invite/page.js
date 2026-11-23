"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export default function InvitePage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    const token = new URLSearchParams(window.location.search).get("token") || "";
    const response = await fetch("/api/v1/auth/invitations/accept", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, name, password }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      setError(body?.error?.message || "The invitation could not be accepted.");
      return;
    }
    setDone(true);
    router.push("/login");
  }

  return (
    <main style={{ maxWidth: 480, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Accept invitation</h1>
      <p>Use at least 12 characters with a letter and a digit. This joins the workspace that sent the link.</p>
      <form onSubmit={onSubmit}>
        <label style={{ display: "block", marginBottom: 12 }}>
          Name
          <input required value={name} onChange={(event) => setName(event.target.value)} style={{ display: "block", width: "100%", marginTop: 6, padding: 8 }} />
        </label>
        <label style={{ display: "block", marginBottom: 12 }}>
          Password
          <input required type="password" value={password} onChange={(event) => setPassword(event.target.value)} style={{ display: "block", width: "100%", marginTop: 6, padding: 8 }} />
        </label>
        {error ? <p>{error}</p> : null}
        <button type="submit" style={{ padding: "8px 16px" }}>{done ? "Accepted" : "Join workspace"}</button>
      </form>
    </main>
  );
}
