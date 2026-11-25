"use client";

export function Icon({ name, size = 18 }) {
  const paths = {
    home: "M4 11.5 12 4l8 7.5V20a1 1 0 0 1-1 1h-5v-6H10v6H5a1 1 0 0 1-1-1z",
    grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
    bot: "M8 9h8M9 14h.01M15 14h.01M7 9V7a5 5 0 0 1 10 0v2M6 9h12v9a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2z",
    bell: "M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15zM10 19a2 2 0 0 0 4 0",
    users: "M8 13a3 3 0 1 0-3-3 3 3 0 0 0 3 3zM16.5 13.5a2.5 2.5 0 1 0-2.5-2.5 2.5 2.5 0 0 0 2.5 2.5zM3.5 19c.4-2 2.2-3 4.5-3s4.1 1 4.5 3M14 16c1.6 0 3 .6 3.6 2",
    user: "M12 12a3.5 3.5 0 1 0-3.5-3.5A3.5 3.5 0 0 0 12 12zM5 19.5c.8-2.6 3-4 7-4s6.2 1.4 7 4",
    search: "M11 18a7 7 0 1 1 0-14 7 7 0 0 1 0 14zM20 20l-3.5-3.5",
    plus: "M12 5v14M5 12h14",
    play: "M8 6v12l10-6z",
    pause: "M8 6h3v12H8zM13 6h3v12h-3z",
    pencil: "M4 20h4l10-10-4-4L4 16zM13 7l4 4",
    more: "M6 12h.01M12 12h.01M18 12h.01",
    shield: "M12 3 5 6v6c0 4.2 2.8 7.2 7 9 4.2-1.8 7-4.8 7-9V6z",
    mail: "M4 7h16v10H4zM4 7l8 6 8-6",
    layers: "M12 4 3 9l9 5 9-5zM6 13l6 3 6-3M6 17l6 3 6-3",
    info: "M12 17v-5M12 8h.01M12 21a9 9 0 1 0-9-9 9 9 0 0 0 9 9z",
    menu: "M4 7h16M4 12h16M4 17h16",
    close: "M6 6l12 12M18 6 6 18",
    check: "M5 12.5 9.5 17 19 7",
    logout: "M10 7V5h9v14h-9v-2M13 12H4M7 9l-3 3 3 3",
    plane: "M3 12l18-7-7 18-2-7z",
    briefcase: "M8 7V5h8v2M4 7h16v12H4z",
    book: "M5 5h7a3 3 0 0 1 3 3v11H8a3 3 0 0 0-3 3zM12 5h7v14h-7",
    house: "M4 11 12 4l8 7v9H4z",
    tag: "M3 12V4h8l10 10-8 8zM7.5 7.5h.01",
    building: "M4 20V6h10v14M14 10h6v10M8 9h2M8 13h2M8 17h2",
    chart: "M4 19h16M7 16V9M12 16V5M17 16v-6",
    cpu: "M9 9h6v6H9zM4 10h3M4 14h3M17 10h3M17 14h3M10 4v3M14 4v3M10 17v3M14 17v3",
    megaphone: "M5 10v4h3l7 4V6L8 10zM16 10a3 3 0 0 1 0 4",
    heart: "M12 19s-7-4.2-7-9a4 4 0 0 1 7-2 4 4 0 0 1 7 2c0 4.8-7 9-7 9z",
    landmark: "M4 9h16M6 9v8M10 9v8M14 9v8M18 9v8M3 19h18M12 3 3 9h18z",
    gear: "M12 15.5A3.5 3.5 0 1 0 8.5 12 3.5 3.5 0 0 0 12 15.5zM12 4v2M12 18v2M4.9 7.1l1.4 1.4M17.7 15.5l1.4 1.4M4 12h2M18 12h2M4.9 16.9l1.4-1.4M17.7 8.5l1.4-1.4",
    calendar: "M5 6h14v13H5zM8 4v4M16 4v4M5 10h14",
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={paths[name] || paths.info} />
    </svg>
  );
}

export function Logo() {
  return (
    <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true">
      <circle cx="16" cy="16" r="3.2" fill="#48D9E8" />
      <ellipse cx="16" cy="16" rx="12" ry="5" fill="none" stroke="#48D9E8" strokeWidth="1.6" transform="rotate(-28 16 16)" />
      <ellipse cx="16" cy="16" rx="12" ry="5" fill="none" stroke="#70E8F2" strokeWidth="1.4" transform="rotate(58 16 16)" />
    </svg>
  );
}

const CATEGORY_ICONS = {
  jobs: "briefcase",
  "real-estate": "house",
  shopping: "tag",
  business: "building",
  finance: "chart",
  technology: "cpu",
  education: "book",
  travel: "plane",
  marketing: "megaphone",
  health: "heart",
  government: "landmark",
  engineering: "gear",
};

export function categoryIcon(slug) {
  return CATEGORY_ICONS[slug] || "grid";
}

export function initials(name) {
  const parts = String(name || "J").trim().split(/\s+/).slice(0, 2);
  return parts.map((part) => part[0]?.toUpperCase() || "").join("") || "J";
}

export function formatUtc(value) {
  if (!value) return "Not scheduled";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return `${new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "UTC",
    hourCycle: "h23",
  }).format(date)} UTC`;
}

export function dayGroup(value) {
  if (!value) return "Earlier";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Earlier";
  const today = new Date();
  const utcDay = (item) => Date.UTC(item.getUTCFullYear(), item.getUTCMonth(), item.getUTCDate());
  const diff = (utcDay(today) - utcDay(date)) / 86400000;
  if (diff === 0) return "Today";
  if (diff === 1) return "Yesterday";
  return new Intl.DateTimeFormat("en", { month: "short", day: "numeric", timeZone: "UTC" }).format(date);
}

export function cadenceLabel(value) {
  return { manual: "Manual", hourly: "Hourly", daily: "Daily", weekly: "Weekly" }[value] || value || "Manual";
}

export function StatusBadge({ state }) {
  if (state === "active") return <span className="badge badge-mint"><span className="dot" /> Active</span>;
  if (state === "paused") return <span className="badge badge-warn">Paused</span>;
  if (state === "pending") return <span className="badge badge-warn">Pending</span>;
  if (state === "rejected" || state === "failed") return <span className="badge badge-danger">{state}</span>;
  if (state === "succeeded") return <span className="badge badge-mint"><Icon name="check" size={14} /> Succeeded</span>;
  return <span className="badge">{state || "Unknown"}</span>;
}

export function Freshness({ value }) {
  const label = value || "unverified";
  const kind = label === "current" ? "badge-mint" : label === "stale" ? "badge-warn" : "";
  return <span className={`badge ${kind}`}>{label}</span>;
}

export function Alert({ children }) {
  if (!children) return null;
  return <div className="alert" role="alert">{children}</div>;
}

export function EmptyState({ title, children, action }) {
  return (
    <div className="empty">
      <h2>{title}</h2>
      <p className="help" style={{ margin: "8px 0 16px" }}>{children}</p>
      {action}
    </div>
  );
}

export function ConfirmDialog({ title, body, confirmLabel, pending, onCancel, onConfirm }) {
  return (
    <div className="dialog-back" onMouseDown={onCancel} onKeyDown={(event) => { if (event.key === "Escape") onCancel(); }}>
      <div className="dialog" role="dialog" aria-modal="true" aria-labelledby="confirm-title" onMouseDown={(event) => event.stopPropagation()}>
        <h2 id="confirm-title">{title}</h2>
        <p className="help" style={{ margin: "8px 0 16px" }}>{body}</p>
        <div className="row">
          <button type="button" className="btn btn-secondary" onClick={onCancel} autoFocus>Cancel</button>
          <button type="button" className="btn btn-danger" onClick={onConfirm} disabled={pending}>{pending ? "Working" : confirmLabel}</button>
        </div>
      </div>
    </div>
  );
}

export function ScheduleSelect({ value, onChange, id }) {
  return (
    <select id={id} value={value} onChange={(event) => onChange(event.target.value)}>
      <option value="manual">Manual</option>
      <option value="hourly">Hourly</option>
      <option value="daily">Daily</option>
      <option value="weekly">Weekly</option>
    </select>
  );
}
