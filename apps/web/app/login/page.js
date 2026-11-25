"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Logo } from "../ui";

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
    <main className="auth">
      <form className="panel auth-card" onSubmit={onSubmit}>
        <div className="brand"><Logo /><span><strong>J3G</strong><span>AGENT HUB</span></span></div>
        <h1 style={{ fontSize: 32 }}>Sign in</h1>
        <p className="lede">Use your username or email. A new account stays closed until an administrator approves it.</p>
        <label className="field" style={{ marginTop: 20 }}>
          <span>Username or email</span>
          <input type="text" required autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} />
        </label>
        <label className="field">
          <span>Password</span>
          <input type="password" required autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
        </label>
        {error ? <p className="error-text" role="alert">{error}</p> : null}
        <button className="btn btn-primary" type="submit" disabled={pending} style={{ width: "100%" }}>{pending ? "Signing in" : "Sign in"}</button>
        <p className="help" style={{ marginTop: 16 }}>No account yet? <a href="/register">Create account</a></p>
      </form>
    </main>
  );
}
