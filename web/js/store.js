// IndexedDB outbox and hazard cache. Riding drops network often, so everything the phone
// records goes into the outbox first and is uploaded in order when the network is back.

import { postBlob, postJSON } from "./api.js";

const DB_NAME = "bumpahead";
const BATCH_KINDS = new Set(["track", "events", "markers", "warnings"]);
const MAX_BATCH = 500;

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
 * kind: "session" | "track" | "events" | "markers" | "warnings" | "motion" | "video" | "finish"
 */
export function enqueue(sessionId, kind, payload) {
  return tx("outbox", "readwrite", (s) => s.add({ sessionId, kind, payload }));
}

export function pendingCount() {
  return tx("outbox", "readonly", (s) => s.count());
}

function readAll() {
  return tx("outbox", "readonly", (s) => s.getAll());
}

function remove(ids) {
  return tx("outbox", "readwrite", (s) => { for (const id of ids) s.delete(id); });
}

async function send(item, payload) {
  const base = `/api/sessions/${item.sessionId}`;
  switch (item.kind) {
    case "session": return postJSON("/api/sessions", payload);
    case "finish": return postJSON(`${base}/finish`, payload);
    case "motion": return postJSON(`${base}/motion`, payload);
    case "video": return postBlob(`${base}/video?seq=${payload.seq}`, payload.blob);
    default: return postJSON(`${base}/${item.kind}`, payload);
  }
}

let flushing = false;

/** Upload queued items in order. Stops at the first failure and keeps the rest for later. */
export async function flush() {
  if (flushing) return { sent: 0, left: await pendingCount() };
  flushing = true;
  let sent = 0;
  try {
    const items = await readAll();
    let i = 0;
    while (i < items.length) {
      const item = items[i];
      try {
        i += await sendOne(items, i);
        sent += 1;
      } catch (err) {
        if (!rejected(err)) throw err;
        // The server refused this item for good (bad data). Drop it so the queue moves on.
        console.error("upload rejected, dropping item", item, err.message);
        await remove([item.id]);
        i += 1;
      }
    }
  } catch (err) {
    console.warn("upload paused:", err.message);
  } finally {
    flushing = false;
  }
  return { sent, left: await pendingCount() };
}

function rejected(err) {
  return err.status >= 400 && err.status < 500 && err.status !== 408 && err.status !== 429;
}

/** Send items[i] (merged with following batches of the same kind). Returns items consumed. */
async function sendOne(items, i) {
  const item = items[i];
  if (BATCH_KINDS.has(item.kind)) {
    // Merge consecutive batches of the same kind and session into one request.
    const group = [item];
    let rows = [...item.payload];
    while (i + group.length < items.length && rows.length < MAX_BATCH) {
      const next = items[i + group.length];
      if (next.kind !== item.kind || next.sessionId !== item.sessionId) break;
      group.push(next);
      rows = rows.concat(next.payload);
    }
    await send(item, rows);
    await remove(group.map((g) => g.id));
    return group.length;
  }
  await send(item, item.payload);
  await remove([item.id]);
  return 1;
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
