"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Icon, Logo, initials } from "./ui";

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const method = (options.method || "GET").toUpperCase();
  if (options.body) headers["Content-Type"] = "application/json";
  if (method !== "GET" && method !== "HEAD") {
    const csrf = sessionStorage.getItem("agent_hub_csrf") || "";
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }
  const response = await fetch(path, { ...options, headers, credentials: "include" });
  const body = await response.json().catch(() => ({}));
  return { response, body };
}

const HubContext = createContext({ me: null, unread: 0, refreshUnread: async () => {} });
export function useHub() {
  return useContext(HubContext);
}

const LINKS = [
  ["Overview", "/dashboard", "home"],
  ["Marketplace", "/marketplace", "grid"],
  ["My agents", "/agents", "bot"],
  ["Notifications", "/notifications", "bell"],
  ["Workspace", "/workspace", "users"],
  ["Account", "/account", "user"],
];

export function AppShell({ children }) {
  const router = useRouter();
  const pathname = usePathname();
  const [me, setMe] = useState(null);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const [ready, setReady] = useState(false);

  const refreshUnread = useCallback(async () => {
    const notes = await api("/api/v1/notifications");
    if (notes.response.ok) {
      setUnread((notes.body.items || []).filter((item) => !item.read).length);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function load() {
      const session = await api("/api/v1/auth/me");
      if (!active) return;
      if (session.response.status === 401) {
        router.push("/login");
        return;
      }
      if (session.body.csrf_token) sessionStorage.setItem("agent_hub_csrf", session.body.csrf_token);
      setMe(session.body);
      const notes = await api("/api/v1/notifications");
      if (active && notes.response.ok) {
        setUnread((notes.body.items || []).filter((item) => !item.read).length);
      }
      setReady(true);
    }
    load();
    return () => {
      active = false;
    };
  }, [router, pathname]);

  useEffect(() => {
    setOpen(false);
    setMenu(false);
  }, [pathname]);

  async function onSignOut() {
    await api("/api/v1/auth/logout", { method: "POST", body: "{}" });
    sessionStorage.removeItem("agent_hub_csrf");
    window.location.href = "/login";
  }

  const links = me?.platform_role === "platform_admin" ? [...LINKS, ["Accounts", "/admin/accounts", "shield"]] : LINKS;

  return (
    <HubContext.Provider value={{ me, unread, refreshUnread, ready }}>
      <div className="app">
        {open ? <button type="button" className="drawer-back" aria-label="Close navigation" onClick={() => setOpen(false)} /> : null}
        <aside className={open ? "sidebar open" : "sidebar"} id="app-nav">
          <Link href="/dashboard" className="brand">
            <Logo />
            <span>
              <strong>J3G</strong>
              <span>AGENT HUB</span>
            </span>
          </Link>
          <nav className="nav-list" aria-label="Workspace">
            {links.map(([label, href, icon]) => {
              const current = pathname === href || (href !== "/dashboard" && pathname.startsWith(href));
              return (
                <Link key={href} href={href} className="nav-link" aria-current={current ? "page" : undefined}>
                  <Icon name={icon} />
                  {label}
                  {href === "/notifications" && unread > 0 ? <span className="nav-count nums">{unread}</span> : null}
                </Link>
              );
            })}
          </nav>
          <div className="sidebar-foot">
            <p className="env-note">Web search · does not book or buy</p>
            <button type="button" className="account-chip" aria-expanded={menu} aria-controls="account-menu" onClick={() => setMenu((value) => !value)}>
              <span className="avatar">{initials(me?.display_name || me?.username)}</span>
              <span>
                {me?.display_name || me?.username || "Account"}
                <small>{me?.email || "Signed in"}</small>
              </span>
            </button>
            {menu ? (
              <div className="account-menu" id="account-menu">
                <Link href="/account">Account settings</Link>
                <button type="button" onClick={onSignOut}><Icon name="logout" size={16} /> Sign out</button>
              </div>
            ) : null}
          </div>
        </aside>
        <div className="main">
          <div className="topbar">
            <button type="button" className="btn btn-secondary menu-toggle" aria-expanded={open} aria-controls="app-nav" onClick={() => setOpen(true)}>
              <Icon name="menu" /> Menu
            </button>
            <span className="avatar">{initials(me?.display_name || me?.username)}</span>
          </div>
          {ready ? children : <div className="stack"><div className="skeleton" /><div className="skeleton" /><div className="skeleton" /></div>}
        </div>
      </div>
    </HubContext.Provider>
  );
}

export async function signOut() {
  await api("/api/v1/auth/logout", { method: "POST", body: "{}" });
  sessionStorage.removeItem("agent_hub_csrf");
  window.location.href = "/login";
}
