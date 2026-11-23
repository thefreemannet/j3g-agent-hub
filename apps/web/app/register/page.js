"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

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
    <main style={{ maxWidth: 480, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36, marginBottom: 8 }}>Create account</h1>
      <p>After you register, you cannot enter the workspace until an administrator approves the account.</p>
      <form onSubmit={onSubmit} style={{ marginTop: 24, padding: 20, background: "#fff", border: "1px solid #d9d3c7" }}>
        <label style={{ display: "block", marginBottom: 12 }}>
          Name
          <input required minLength={2} value={name} onChange={(event) => setName(event.target.value)} style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }} />
        </label>
        <label style={{ display: "block", marginBottom: 12 }}>
          Email
          <input type="email" required autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }} />
        </label>
        <label style={{ display: "block", marginBottom: 12 }}>
          Password
          <input type="password" required autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }} />
        </label>
        <p>Use at least 12 characters, with a letter and a number.</p>
        {error ? <p>{error}</p> : null}
        <button type="submit" disabled={pending} style={{ padding: "8px 16px" }}>
          {pending ? "Creating account" : "Create account"}
        </button>
      </form>
      <p>
        Already registered? <a href="/login">Sign in</a>
      </p>
    </main>
  );
}
