// Streaming bump detector. Line-by-line mirror of bumpahead/bumps.py (see the algorithm there).
// Checked against tests/fixtures/bumps_cases.json in web/tests.html. Change both or neither.

import { interpHeading } from "./geo.js";

const PARAM_KEYS = [
  "GRAVITY_ALPHA", "BASELINE_WINDOW_S", "A_MIN", "K_MAD", "SPEED_GATE_KMH",
  "REFRACTORY_S", "FEATURE_WINDOW_S", "BASELINE_MIN_SAMPLES", "GPS_MAX_AGE_S",
];

function median(sorted) {
  const n = sorted.length, mid = Math.floor(n / 2);
  return n % 2 === 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

function lerp(a, b, f) {
  if (a == null) return b;
  if (b == null) return a;
  return a + (b - a) * f;
}

const asc = (x, y) => x - y;

export class BumpDetector {
  /** @param {object} cfg values from GET /api/config */
  constructor(cfg) {
    this.p = {};
    for (const k of PARAM_KEYS) {
      if (cfg[k] == null) throw new Error(`missing config ${k}`);
      this.p[k] = cfg[k];
    }
    this.g = null;
    this.hist = []; // [t, a_v]
    this.fixes = [];
    this.lastTriggerT = -Infinity;
    this.pending = null;
  }

  /** @param {{t:number, lat:number, lon:number, speed_mps:?number, heading_deg:?number, accuracy_m:?number}} fix */
  addGps(fix) {
    this.fixes.push(fix);
    if (this.fixes.length > 20) this.fixes.shift();
  }

  speedOk(t) {
    if (this.fixes.length === 0) return false;
    const last = this.fixes[this.fixes.length - 1];
    if (t - last.t > this.p.GPS_MAX_AGE_S || last.speed_mps == null) return false;
    return last.speed_mps * 3.6 >= this.p.SPEED_GATE_KMH;
  }

  gpsAt(t) {
    let before = null, after = null;
    for (const f of this.fixes) {
      if (f.t <= t) before = f;
      else if (after === null) after = f;
    }
    if (before === null) return after;
    if (after === null) return before;
    const span = after.t - before.t;
    const fr = span <= 0 ? 0 : (t - before.t) / span;
    return {
      t,
      lat: before.lat + (after.lat - before.lat) * fr,
      lon: before.lon + (after.lon - before.lon) * fr,
      speed_mps: lerp(before.speed_mps, after.speed_mps, fr),
      heading_deg: interpHeading(before.heading_deg, after.heading_deg, fr),
      accuracy_m: lerp(before.accuracy_m, after.accuracy_m, fr),
    };
  }

  finalize() {
    const { t: t0, thr } = this.pending;
    this.pending = null;
    const w = this.p.FEATURE_WINDOW_S;
    let peak = 0, vmax = -Infinity, vmin = Infinity, dur = 0, prevT = null;
    for (const [t, av] of this.hist) {
      if (t < t0 - w || t > t0 + w) { prevT = t; continue; }
      const a = Math.abs(av);
      if (a > peak) peak = a;
      if (av > vmax) vmax = av;
      if (av < vmin) vmin = av;
      if (a > thr && prevT !== null) dur += t - prevT;
      prevT = t;
    }
    const fix = this.gpsAt(t0);
    if (fix === null) return null;
    return {
      t: t0, lat: fix.lat, lon: fix.lon, speed_mps: fix.speed_mps,
      heading_deg: fix.heading_deg, accuracy_m: fix.accuracy_m,
      peak, p2p: vmax - vmin, duration_ms: dur * 1000,
    };
  }

  /** One accelerationIncludingGravity sample. Returns events finished by this sample. */
  addMotion(t, ax, ay, az) {
    const out = [];
    const alpha = this.p.GRAVITY_ALPHA;
    if (this.g === null) { this.g = [ax, ay, az]; return out; }
    const g = this.g;
    g[0] = alpha * g[0] + (1 - alpha) * ax;
    g[1] = alpha * g[1] + (1 - alpha) * ay;
    g[2] = alpha * g[2] + (1 - alpha) * az;
    const gn = Math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]);
    if (gn < 1e-6) return out;
    const av = ((ax - g[0]) * g[0] + (ay - g[1]) * g[1] + (az - g[2]) * g[2]) / gn;

    let thr = null;
    if (this.hist.length >= this.p.BASELINE_MIN_SAMPLES) {
      const vals = this.hist.map(([, v]) => Math.abs(v)).sort(asc);
      const med = median(vals);
      const mad = median(vals.map((v) => Math.abs(v - med)).sort(asc));
      thr = Math.max(this.p.A_MIN, med + this.p.K_MAD * mad);
    }

    this.hist.push([t, av]);
    const cutoff = t - this.p.BASELINE_WINDOW_S;
    while (this.hist.length && this.hist[0][0] < cutoff) this.hist.shift();

    if (this.pending !== null && t >= this.pending.t + this.p.FEATURE_WINDOW_S) {
      const ev = this.finalize();
      if (ev !== null) out.push(ev);
    }

    if (thr !== null && this.pending === null &&
        t - this.lastTriggerT >= this.p.REFRACTORY_S &&
        Math.abs(av) > thr && this.speedOk(t)) {
      this.pending = { t, thr };
      this.lastTriggerT = t;
    }
    return out;
  }

  flush() {
    if (this.pending === null) return [];
    const ev = this.finalize();
    return ev === null ? [] : [ev];
  }
}

/** Offline run, same as bumpahead.bumps.detect: motion rows [t, ax, ay, az], fixes sorted by t. */
export function detect(motion, fixes, cfg) {
  const det = new BumpDetector(cfg);
  const events = [];
  let gi = 0;
  for (const [t, ax, ay, az] of motion) {
    while (gi < fixes.length && fixes[gi].t <= t) det.addGps(fixes[gi++]);
    events.push(...det.addMotion(t, ax, ay, az));
  }
  events.push(...det.flush());
  return events;
}
