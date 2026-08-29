


// Central API + WebSocket helpers.
// In dev, Vite proxies /api and /ws to the backend. In production the frontend
// is served by the same FastAPI process, so same-origin paths just work.
// Override with VITE_API_BASE / VITE_WS_URL when hosting split services.

const API_BASE = import.meta.env.VITE_API_BASE || "";

export function wsUrl() {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host = API_BASE
    ? API_BASE.replace(/^https?:/, proto)
    : `${proto}//${window.location.host}`;
  return `${host}/ws/live-stream`;
}

async function req(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json();
}

export const api = {
  enqueue: (body) =>
    req("/api/tasks", { method: "POST", body: JSON.stringify(body) }),

  burst: (count, opts = {}) =>
    req("/api/tasks/burst", {
      method: "POST",
      body: JSON.stringify({ count, ...opts }),
    }),

  state: () => req("/api/tasks/state"),

  task: (id) => req(`/api/tasks/${id}`),

  setErrorRate: (rate) =>
    req(`/api/chaos/toggle-error-rate?rate=${rate}`, { method: "POST" }),

  killWorker: (id) =>
    req(`/api/chaos/kill-worker?id=${encodeURIComponent(id)}`, {
      method: "POST",
    }),

  reviveWorker: (id) =>
    req(`/api/chaos/revive-worker?id=${encodeURIComponent(id)}`, {
      method: "POST",
    }),

  replayDlq: () => req("/api/dlq/replay", { method: "POST" }),

  health: () => req("/api/health"),
};



