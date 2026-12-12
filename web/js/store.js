// IndexedDB outbox and hazard cache. Riding drops network often, so everything the phone
// records goes into the outbox first and is uploaded in order when the network is back.
//
// Each batch gets a batch_id (UUID) when it is queued. The server ignores a batch id it has
// already stored, so a retry after a lost response never duplicates data.

import { postBlob, postJSON } from "./api.js";

const DB_NAME = "bumpahead";
const BATCH_KINDS = new Set(["track", "events", "markers", "warnings", "clean_passes"]);

let dbPromise = null;

function openDb() {
  if (!dbPromise) {
    dbPromise = new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => {
        const db = req.result;
        db.createObjectStore("outbox", { keyPath: "id", autoIncrement: true });
        db.createObjectStore("hazards", { keyPath: "id" });
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  return dbPromise;
}

function tx(store, mode, fn) {
  return openDb().then((db) => new Promise((resolve, reject) => {
    const t = db.transaction(store, mode);
    const result = fn(t.objectStore(store));
    t.oncomplete = () => resolve(result && "result" in result ? result.result : result);
    t.onerror = () => reject(t.error);
  }));
}

/** Anonymous random device id, kept on this phone only. */
export function deviceId() {
  let id = localStorage.getItem("bumpahead.device_id");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("bumpahead.device_id", id);
  }
  return id;
}

/**
 * Queue an item for upload.
 * kind: "session" | "track" | "events" | "markers" | "warnings" | "clean_passes" | "motion" |
 *       "video" | "finish"
 */
export function enqueue(sessionId, kind, payload) {
  const item = { sessionId, kind, payload };
  if (BATCH_KINDS.has(kind)) item.batchId = crypto.randomUUID();
  return tx("outbox", "readwrite", (s) => s.add(item));
}

export function pendingCount() {
  return tx("outbox", "readonly", (s) => s.count());
}

function readAll() {
  return tx("outbox", "readonly", (s) => s.getAll());
}

function remove(id) {
  return tx("outbox", "readwrite", (s) => s.delete(id));
}

function send(item) {
  const base = `/api/sessions/${item.sessionId}`;
  switch (item.kind) {
    case "session": return postJSON("/api/sessions", item.payload);
    case "finish": return postJSON(`${base}/finish`, item.payload);
    case "motion": return postJSON(`${base}/motion`, item.payload);
    case "video": return postBlob(`${base}/video?seq=${item.payload.seq}`, item.payload.blob);
    default: return postJSON(`${base}/${item.kind}`, { batch_id: item.batchId, items: item.payload });
  }
}

/** 4xx other than timeout / rate limit: the server will never accept this item. */
function rejected(err) {
  return err.status >= 400 && err.status < 500 && err.status !== 408 && err.status !== 429;
}

let flushing = false;

/** Upload queued items in order. Stops at the first network failure and keeps the rest. */
export async function flush() {
  if (flushing) return { sent: 0, left: await pendingCount() };
  flushing = true;
  let sent = 0;
  try {
    for (const item of await readAll()) {
      try {
        await send(item);
        sent += 1;
      } catch (err) {
        if (!rejected(err)) throw err;
        console.error("upload rejected, dropping item", item.kind, err.message);
      }
      await remove(item.id);
    }
  } catch (err) {
    console.warn("upload paused:", err.message);
  } finally {
    flushing = false;
  }
  return { sent, left: await pendingCount() };
}

/** Drop everything waiting to upload (after "Delete my data", so nothing is sent again). */
export function clearOutbox() {
  return tx("outbox", "readwrite", (s) => s.clear());
}

/** Ask the server to delete every session this phone's anonymous id uploaded. */
export async function deleteMyData() {
  const res = await fetch(`/api/devices/${encodeURIComponent(deviceId())}`, { method: "DELETE" });
  if (!res.ok) {
    let msg = `${res.status}`;
    try { msg = (await res.json()).error.message; } catch { /* not JSON */ }
    throw new Error(msg);
  }
  await clearOutbox();
  return res.json();
}

/** Replace the cached hazard list (used when offline). */
export function saveHazards(list) {
  return tx("hazards", "readwrite", (s) => {
    s.clear();
    for (const h of list) s.put(h);
  });
}

export function loadHazards() {
  return tx("hazards", "readonly", (s) => s.getAll());
}
