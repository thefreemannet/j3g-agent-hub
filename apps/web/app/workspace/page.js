"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Nav, api, cardStyle, fieldStyle, pageStyle } from "../shell";

export default function WorkspacePage() {
  const router = useRouter();
  const [me, setMe] = useState(null);
  const [members, setMembers] = useState([]);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("member");
  const [invite, setInvite] = useState(null);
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
    const result = await api("/api/v1/workspaces/members");
    if (!result.response.ok) {
      setError(result.body?.error?.message || "Members could not be loaded.");
      return;
    }
    setMembers(result.body.items || []);
  }

  useEffect(() => {
    load();
  }, [router]);

  async function onInvite(event) {
    event.preventDefault();
    setError("");
    setInvite(null);
    const result = await api("/api/v1/workspaces/invitations", {
      method: "POST",
      body: JSON.stringify({ email, role }),
    });
    if (!result.response.ok) {
      setError(result.body?.error?.message || "The invitation could not be created.");
      return;
    }
    setInvite(result.body);
    setEmail("");
  }

  const link = invite ? `${window.location.origin}/invite?token=${encodeURIComponent(invite.token)}` : "";

  return (
    <main style={pageStyle}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Workspace</h1>
      <Nav me={me} />
      {error ? <p>{error}</p> : null}
      <section style={cardStyle}>
        <h2>Members</h2>
        <ul>
          {members.map((member) => (
            <li key={member.user_id}>
              {member.display_name} · {member.email} · {member.role}
            </li>
          ))}
        </ul>
      </section>
      <section style={cardStyle}>
        <h2>Invite</h2>
        <p>Email delivery is not configured. Copy the link and send it yourself. It expires in 7 days.</p>
        <form onSubmit={onInvite}>
          <input required type="email" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} style={fieldStyle} />
          <select value={role} onChange={(event) => setRole(event.target.value)} style={fieldStyle}>
            <option value="member">Member</option>
            <option value="admin">Admin</option>
          </select>
          <button type="submit" style={{ padding: "8px 16px" }}>Create invitation</button>
        </form>
        {link ? (
          <p>
            Invitation link: <a href={link}>{link}</a>
          </p>
        ) : null}
      </section>
    </main>
  );
}
