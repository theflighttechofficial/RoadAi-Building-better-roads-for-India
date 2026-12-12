// Thin wrappers around the BumpAhead HTTP API (PLAN 6.11).

const CONFIG_KEY = "bumpahead.config";

async function check(res) {
  if (!res.ok) {
    // Server errors look like {"error": {"code", "message"}}.
    let message = `${res.status} ${res.statusText}`;
    let code = null;
    try {
      const body = await res.json();
      if (body && body.error) ({ code, message } = body.error);
    } catch { /* not JSON */ }
    const err = new Error(message);
    err.status = res.status;
    err.code = code;
    throw err;
  }
  return res.json();
}

/** Thresholds from the server. Falls back to the last copy so the app starts offline. */
export async function getConfig() {
  try {
    const cfg = await check(await fetch("/api/config", { cache: "no-store" }));
    localStorage.setItem(CONFIG_KEY, JSON.stringify(cfg));
    return cfg;
  } catch (err) {
    const saved = localStorage.getItem(CONFIG_KEY);
    if (saved) return JSON.parse(saved);
    throw err;
  }
}

export async function postJSON(path, body) {
  return check(await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }));
}

export async function postBlob(path, blob) {
  return check(await fetch(path, { method: "POST", body: blob }));
}

export async function getJSON(path) {
  return check(await fetch(path, { cache: "no-store" }));
}

/** Hazards in a bounding box [south, west, north, east]. */
export async function getHazards(bbox, status = "confirmed") {
  const q = new URLSearchParams({ status });
  if (bbox) q.set("bbox", bbox.map((v) => v.toFixed(5)).join(","));
  return getJSON(`/api/hazards?${q}`);
}
