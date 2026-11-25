"use client";

import { useEffect, useState } from "react";
import { AppShell, api, signOut, useHub } from "../shell";
import { Alert } from "../ui";

function Account() {
  const { me } = useHub();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (me?.username) setUsername(me.username);
  }, [me]);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (password !== confirm) {
      setError("The two passwords do not match.");
      return;
    }
    setPending(true);
    const result = await api("/api/v1/auth/account", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    setPending(false);
    if (result.response.status === 401) return;
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The account could not be updated.");
      return;
    }
    setPassword("");
    setConfirm("");
    setMessage(`Saved. Sign in next time as ${result.body.username}.`);
  }

  return (
    <>
      <header className="page-head">
        <div>
          <p className="kicker">Account</p>
          <h1>{me?.display_name || "Account"}</h1>
          <p className="lede">{me?.email}</p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={signOut}>Sign out</button>
      </header>
      <section className="panel" style={{ maxWidth: 520 }}>
        <h2>Sign-in details</h2>
        <p className="help">Set the username and type a new password. The password stays in this browser and is not shown back to you.</p>
        <form onSubmit={onSubmit} style={{ marginTop: 16 }}>
          <label className="field">
            <span>Username</span>
            <input required value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" />
          </label>
          <label className="field">
            <span>New password</span>
            <input type="password" required value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="new-password" aria-describedby="password-help" />
          </label>
          <label className="field">
            <span>Repeat password</span>
            <input type="password" required value={confirm} onChange={(event) => setConfirm(event.target.value)} autoComplete="new-password" />
            <span className="help" id="password-help">Use at least 12 characters, with a letter and a number.</span>
          </label>
          {error ? <Alert>{error}</Alert> : null}
          {message ? <p className="toast" role="status" style={{ position: "static", marginBottom: 12 }}>{message}</p> : null}
          <button className="btn btn-primary" type="submit" disabled={pending}>{pending ? "Saving" : "Save account"}</button>
        </form>
      </section>
    </>
  );
}

export default function AccountPage() {
  return <AppShell><Account /></AppShell>;
}
