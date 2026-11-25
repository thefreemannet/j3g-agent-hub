"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Logo } from "../ui";

export default function InvitePage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    const token = new URLSearchParams(window.location.search).get("token") || "";
    if (!token) {
      setError("This invitation link is missing its token.");
      setPending(false);
      return;
    }
    const response = await fetch("/api/v1/auth/invitations/accept", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, name, password }),
    });
    const body = await response.json().catch(() => ({}));
    setPending(false);
    if (!response.ok) {
      setError(body?.error?.message || "The invitation could not be accepted. It may have expired.");
      return;
    }
    router.push("/login");
  }

  return (
    <main className="auth">
      <form className="panel auth-card" onSubmit={onSubmit}>
        <div className="brand"><Logo /><span><strong>J3G</strong><span>AGENT HUB</span></span></div>
        <h1 style={{ fontSize: 32 }}>Accept invitation</h1>
        <p className="lede">This joins the workspace that sent the link.</p>
        <label className="field" style={{ marginTop: 20 }}>
          <span>Name</span>
          <input required value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label className="field">
          <span>Password</span>
          <input required type="password" value={password} onChange={(event) => setPassword(event.target.value)} aria-describedby="invite-help" />
          <span className="help" id="invite-help">Use at least 12 characters, with a letter and a number.</span>
        </label>
        {error ? <p className="error-text" role="alert">{error}</p> : null}
        <button className="btn btn-primary" type="submit" disabled={pending}>{pending ? "Joining" : "Join workspace"}</button>
      </form>
    </main>
  );
}
