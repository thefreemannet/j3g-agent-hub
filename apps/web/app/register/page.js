"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Logo } from "../ui";

export default function RegisterPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      const response = await fetch("/api/v1/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password }),
      });
      const body = await response.json();
      if (!response.ok) {
        setError(body?.error?.message || "The account could not be created.");
        setPending(false);
        return;
      }
      router.push("/waiting");
    } catch {
      setError("The hub could not be reached.");
      setPending(false);
    }
  }

  return (
    <main className="auth">
      <form className="panel auth-card" onSubmit={onSubmit}>
        <div className="brand"><Logo /><span><strong>J3G</strong><span>AGENT HUB</span></span></div>
        <h1 style={{ fontSize: 32 }}>Create account</h1>
        <p className="lede">After you register, you cannot enter the workspace until an administrator approves the account.</p>
        <label className="field" style={{ marginTop: 20 }}>
          <span>Name</span>
          <input required minLength={2} value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label className="field">
          <span>Email</span>
          <input type="email" required autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} />
        </label>
        <label className="field">
          <span>Password</span>
          <input type="password" required autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} aria-describedby="reg-help" />
          <span className="help" id="reg-help">Use at least 12 characters, with a letter and a number.</span>
        </label>
        {error ? <p className="error-text" role="alert">{error}</p> : null}
        <button className="btn btn-primary" type="submit" disabled={pending} style={{ width: "100%" }}>{pending ? "Creating account" : "Create account"}</button>
        <p className="help" style={{ marginTop: 16 }}>Already registered? <a href="/login">Sign in</a></p>
      </form>
    </main>
  );
}
