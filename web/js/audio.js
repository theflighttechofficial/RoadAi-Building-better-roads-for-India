// Voice clip playback through the Web Audio API. Browsers block audio until a user gesture,
// so unlock() must run inside the Start tap. Clips are pre-generated MP3 files in web/audio/.

let ctx = null;
const buffers = new Map();

/** Call from a user tap. Plays one silent sample so later warnings can play. */
export async function unlock() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return false;
  ctx = ctx || new AC();
  if (ctx.state === "suspended") await ctx.resume();
  const src = ctx.createBufferSource();
  src.buffer = ctx.createBuffer(1, 1, 22050);
  src.connect(ctx.destination);
  src.start(0);
  return true;
}

async function load(name) {
  if (buffers.has(name)) return buffers.get(name);
  const res = await fetch(`audio/${name}.mp3`);
  if (!res.ok) throw new Error(`missing clip ${name}`);
  const buf = await ctx.decodeAudioData(await res.arrayBuffer());
  buffers.set(name, buf);
  return buf;
}

/** Fetch and decode clips ahead of time, so the first warning plays without delay. */
export async function preload(names) {
  if (!ctx) return;
  await Promise.all(names.map((n) => load(n).catch(() => null)));
}

/** Play the first clip that exists, e.g. ["ta_pothole_left", "ta_pothole"]. */
export async function play(names) {
  if (!ctx) return null;
  for (const name of names) {
    try {
      const src = ctx.createBufferSource();
      src.buffer = await load(name);
      src.connect(ctx.destination);
      src.start(0);
      return name;
    } catch {
      // try the next, less specific clip
    }
  }
  return null;
}

/** One short vibration where supported (Android). */
export function buzz(ms = 200) {
  if (navigator.vibrate) navigator.vibrate(ms);
}
