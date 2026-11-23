"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      const response = await fetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ login: email, password }),
      });
      const body = await response.json();
      if (!response.ok) {
        setError(body?.error?.message || "Sign in failed.");
        setPending(false);
        return;
      }
      sessionStorage.setItem("agent_hub_csrf", body.csrf_token || "");
      router.push("/dashboard");
    } catch {
      setError("The hub could not be reached.");
      setPending(false);
    }
  }

  return (
    <main style={{ maxWidth: 480, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36, marginBottom: 8 }}>Sign in</h1>
      <p>Use your username or email. A new account stays closed until an administrator approves it.</p>
      <form onSubmit={onSubmit} style={{ marginTop: 24, padding: 20, background: "#fff", border: "1px solid #d9d3c7" }}>
        <label style={{ display: "block", marginBottom: 12 }}>
          Username or email
          <input
            type="text"
            required
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }}
          />
        </label>
        <label style={{ display: "block", marginBottom: 12 }}>
          Password
          <input
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }}
          />
        </label>
        {error ? <p>{error}</p> : null}
        <button type="submit" disabled={pending} style={{ padding: "8px 16px" }}>
          {pending ? "Signing in" : "Sign in"}
        </button>
      </form>
      <p>
        No account yet? <a href="/register">Create account</a>
      </p>
    </main>
  );
}
