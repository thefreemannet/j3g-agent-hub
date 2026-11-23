"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Nav, api, cardStyle, pageStyle } from "../shell";

export default function NotificationsPage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [items, setItems] = useState([]);
  const [prefs, setPrefs] = useState(null);
  const [error, setError] = useState("");

  async function load() {
    const session = await api("/api/v1/auth/me");
    if (session.response.status === 401) {
      router.push("/login");
      return;
    }
    if (session.body.csrf_token) {
      sessionStorage.setItem("agent_hub_csrf", session.body.csrf_token);
    }
    setMe(session.body);
    const [noteResult, prefResult] = await Promise.all([
      api("/api/v1/notifications"),
      api("/api/v1/notification-preferences"),
    ]);
    setItems(noteResult.body.items || []);
    setPrefs(prefResult.body || null);
  }

  useEffect(() => {
    load();
  }, [router]);

  async function onRead(id) {
    const result = await api(`/api/v1/notifications/${id}/read`, { method: "POST", body: "{}" });
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The notification could not be marked read.");
      return;
    }
    await load();
  }

  return (
    <main style={pageStyle}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Notifications</h1>
      <Nav me={me} />
      {error ? <p>{error}</p> : null}
      <section style={cardStyle}>
        <p>In-app delivery is on. Email is not configured, so no mail is sent.</p>
        <p>Digest: {prefs?.digest || "immediate"}</p>
      </section>
      {items.length === 0 ? <p>No notifications yet.</p> : null}
      <ul>
        {items.map((item) => (
          <li key={item.id} style={{ marginBottom: 12 }}>
            <strong>{item.title}</strong> · {item.read ? "read" : "unread"} · {item.created_at} UTC
            <br />
            {item.body}{" "}
            {item.read ? null : (
              <button type="button" onClick={() => onRead(item.id)}>
                Mark read
              </button>
            )}
          </li>
        ))}
      </ul>
    </main>
  );
}
