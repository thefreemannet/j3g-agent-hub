"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

export default function AccountPage() {
  const router = useRouter();
  const [username, setUsername] = useState("thefreemannet");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    fetch("/api/v1/auth/me", { credentials: "include" })
      .then(async (response) => {
        if (response.status === 401) {
          router.push("/login");
          return;
        }
        const body = await response.json();
        if (body.csrf_token) {
          sessionStorage.setItem("agent_hub_csrf", body.csrf_token);
        }
        if (body.username) {
          setUsername(body.username);
        }
      })
      .catch(() => setError("The hub could not be reached."));
  }, [router]);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (password !== confirm) {
      setError("The two passwords do not match.");
      return;
    }
    setPending(true);
    const response = await fetch("/api/v1/auth/account", {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": sessionStorage.getItem("agent_hub_csrf") || "",
      },
      body: JSON.stringify({ username, password }),
    });
    const body = await response.json().catch(() => ({}));
    setPending(false);
    if (response.status === 401) {
      router.push("/login");
      return;
    }
    if (!response.ok) {
      setError(body?.error?.message || "The account could not be updated.");
      return;
    }
    setPassword("");
    setConfirm("");
    setMessage(`Saved. Sign in next time as ${body.username}.`);
  }

  return (
    <main style={{ maxWidth: 480, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Account</h1>
      <p>Set the username and type a new password. The password stays in this browser and is not shown back to you.</p>
      <form onSubmit={onSubmit} style={{ marginTop: 24, padding: 20, background: "#fff", border: "1px solid #d9d3c7" }}>
        <label style={{ display: "block", marginBottom: 12 }}>
          Username
          <input required value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }} />
        </label>
        <label style={{ display: "block", marginBottom: 12 }}>
          New password
          <input type="password" required value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="new-password" style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }} />
        </label>
        <label style={{ display: "block", marginBottom: 12 }}>
          Repeat password
          <input type="password" required value={confirm} onChange={(event) => setConfirm(event.target.value)} autoComplete="new-password" style={{ display: "block", width: "100%", marginTop: 6, padding: 8, boxSizing: "border-box" }} />
        </label>
        <p>Use at least 12 characters, with a letter and a number.</p>
        {error ? <p>{error}</p> : null}
        {message ? <p>{message}</p> : null}
        <button type="submit" disabled={pending} style={{ padding: "8px 16px" }}>
          {pending ? "Saving" : "Save account"}
        </button>
      </form>
      <p>
        <a href="/agents">Back to agents</a>
      </p>
    </main>
  );
}
