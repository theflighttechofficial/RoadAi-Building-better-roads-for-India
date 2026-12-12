// Warning distance and trigger logic. Mirror of bumpahead/warn.py (see the rules there).
// Checked against tests/fixtures/warn_cases.json in web/tests.html. Change both or neither.

import { bearingDeg, haversineM, headingDiff, pointSegmentXY, toLocalXY } from "./geo.js";

const PARAM_KEYS = [
  "T_REACT", "A_DECEL", "GPS_BUFFER_M", "D_MIN_M", "SPEED_SMOOTH_S", "AHEAD_BEARING_DEG",
  "SAME_DIRECTION_DEG", "WARN_COOLDOWN_S", "SIDE_BAND_M", "SIDE_MAX_ACCURACY_M", "SPEED_GATE_KMH",
];
// Hazard type (or, for old data, camera label) -> voice clip kind.
const TYPE_BY_LABEL = { pothole: "pothole", speed_breaker: "speedbreaker", crack: "rough", other: "rough" };

export function params(cfg) {
  const p = {};
  for (const k of PARAM_KEYS) {
    if (cfg[k] == null) throw new Error(`missing config ${k}`);
    p[k] = cfg[k];
  }
  return p;
}

export function warnDistance(v, p) {
  return Math.max(p.D_MIN_M, v * p.T_REACT + v * v / (2 * p.A_DECEL) + p.GPS_BUFFER_M);
}

export function sideOf(lat, lon, heading, hLat, hLon, accuracy, p) {
  if (accuracy == null || accuracy > p.SIDE_MAX_ACCURACY_M) return null;
  const [x, y] = toLocalXY(lat, lon, hLat, hLon);
  const th = heading * Math.PI / 180;
  const cross = x * Math.cos(th) - y * Math.sin(th); // metres right of the heading line
  if (cross > p.SIDE_BAND_M) return "right";
  if (cross < -p.SIDE_BAND_M) return "left";
  return "centre";
}

export function clipNames(lang, label, side) {
  const kind = TYPE_BY_LABEL[label || "pothole"] || "pothole";
  const names = side ? [`${lang}_${kind}_${side}`] : [];
  return names.concat([`${lang}_${kind}`]);
}

const confirmed = (hazards) => hazards.filter((h) => h.status === "confirmed");

export class Warner {
  constructor(hazards, lang, cfg) {
    this.p = params(cfg);
    this.lang = lang;
    this.hazards = confirmed(hazards);
    this.speeds = [];
    this.lastWarned = new Map();
  }

  setHazards(hazards) { this.hazards = confirmed(hazards); }

  smoothedSpeed(t) {
    const recent = this.speeds.filter(([ts]) => ts > t - this.p.SPEED_SMOOTH_S).map(([, v]) => v);
    if (!recent.length) return null;
    let sum = 0;
    for (const v of recent) sum += v;
    return sum / recent.length;
  }

  /** One GPS fix in; warnings triggered by it out. */
  update(fix) {
    const t = fix.t;
    if (fix.speed_mps != null) this.speeds.push([t, fix.speed_mps]);
    this.speeds = this.speeds.filter(([ts]) => ts > t - this.p.SPEED_SMOOTH_S);
    const v = this.smoothedSpeed(t);
    const heading = fix.heading_deg;
    if (v == null || heading == null || v * 3.6 < this.p.SPEED_GATE_KMH) return [];
    const dWarn = warnDistance(v, this.p);
    const out = [];
    for (const h of this.hazards) {
      const d = haversineM(fix.lat, fix.lon, h.lat, h.lon);
      if (d > dWarn) continue;
      if (headingDiff(bearingDeg(fix.lat, fix.lon, h.lat, h.lon), heading) > this.p.AHEAD_BEARING_DEG) continue;
      if (h.heading_deg != null && headingDiff(h.heading_deg, heading) > this.p.SAME_DIRECTION_DEG) continue;
      const last = this.lastWarned.get(h.id);
      if (last != null && t - last < this.p.WARN_COOLDOWN_S) continue;
      this.lastWarned.set(h.id, t);
      const side = sideOf(fix.lat, fix.lon, heading, h.lat, h.lon, fix.accuracy_m, this.p);
      out.push({
        t, hazard_id: h.id, distance_m: d, speed_mps: v, d_warn: dWarn, side,
        lat: fix.lat, lon: fix.lon, clips: clipNames(this.lang, h.type || h.label, side),
      });
    }
    return out;
  }
}

/** Run over a recorded track, same as bumpahead.warn.replay. */
export function replay(fixes, hazards, lang, cfg) {
  const w = new Warner(hazards, lang, cfg);
  const out = [];
  for (const f of fixes) out.push(...w.update(f));
  return out;
}

// --- Clean passes on the phone (Rider level uploads no track). Mirror of warn.CleanPasser. ---

const CLEAN_KEYS = ["CLEAN_PASS_RADIUS_M", "CLEAN_PASS_HEADING_DEG", "CLEAN_PASS_NO_BUMP_M", "SPEED_GATE_KMH"];

export function cleanPassParams(cfg) {
  const p = {};
  for (const k of CLEAN_KEYS) {
    if (cfg[k] == null) throw new Error(`missing config ${k}`);
    p[k] = cfg[k];
  }
  return p;
}

/** PLAN 6.3 step 4 for one segment a->b. Same rule as warn.segment_crosses. */
export function segmentCrosses(a, b, h, p) {
  const gate = p.SPEED_GATE_KMH / 3.6;
  if ((a.speed_mps || 0) < gate || (b.speed_mps || 0) < gate) return false;
  const [ax, ay] = toLocalXY(h.lat, h.lon, a.lat, a.lon);
  const [bx, by] = toLocalXY(h.lat, h.lon, b.lat, b.lon);
  if (pointSegmentXY(0, 0, ax, ay, bx, by) > p.CLEAN_PASS_RADIUS_M) return false;
  if (h.heading_deg == null) return true;
  const heading = Math.hypot(bx - ax, by - ay) >= 1 ? bearingDeg(a.lat, a.lon, b.lat, b.lon) : a.heading_deg;
  return heading != null && headingDiff(heading, h.heading_deg) <= p.CLEAN_PASS_HEADING_DEG;
}

const tracked = (hazards) => new Map(
  hazards.filter((h) => h.status === "candidate" || h.status === "confirmed").map((h) => [h.id, h]));

export class CleanPasser {
  constructor(hazards, cfg) {
    this.p = cleanPassParams(cfg);
    this.hazards = tracked(hazards);
    this.prev = null;
    this.bumps = [];
    this.pending = new Map();
    this.done = new Set();
  }

  setHazards(hazards) { this.hazards = tracked(hazards); }

  addBump(lat, lon) { this.bumps.push([lat, lon]); }

  bumped(h) {
    return this.bumps.some(([lat, lon]) => haversineM(lat, lon, h.lat, h.lon) <= this.p.CLEAN_PASS_NO_BUMP_M);
  }

  report(hid) {
    const seen = this.pending.get(hid);
    this.pending.delete(hid);
    this.done.add(hid);
    const h = seen.hazard;
    if (this.bumped(h)) return [];
    return [{ t: seen.t, hazard_id: hid, lat: h.lat, lon: h.lon,
      heading_deg: h.heading_deg == null ? null : h.heading_deg, speed_mps: seen.speed_mps }];
  }

  /** One GPS fix in; clean passes that became final out. */
  update(fix) {
    const out = [];
    const a = this.prev;
    this.prev = fix;
    if (a) {
      for (const [hid, h] of this.hazards) {
        if (!this.done.has(hid) && !this.pending.has(hid) && segmentCrosses(a, fix, h, this.p)) {
          this.pending.set(hid, { t: fix.t, speed_mps: fix.speed_mps == null ? null : fix.speed_mps, hazard: h });
        }
      }
    }
    for (const hid of [...this.pending.keys()].sort((x, y) => x - y)) {
      const h = this.pending.get(hid).hazard;
      if (haversineM(fix.lat, fix.lon, h.lat, h.lon) > this.p.CLEAN_PASS_NO_BUMP_M) out.push(...this.report(hid));
    }
    return out;
  }

  finish() {
    const out = [];
    for (const hid of [...this.pending.keys()].sort((x, y) => x - y)) out.push(...this.report(hid));
    return out;
  }
}

/** Run over a recorded ride, same as bumpahead.warn.clean_passes. */
export function cleanPasses(fixes, bumps, hazards, cfg) {
  const cp = new CleanPasser(hazards, cfg);
  const stream = fixes.map((f) => [f.t, 0, f]).concat(bumps.map((b) => [b.t, 1, b]));
  stream.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  const out = [];
  for (const [, kind, row] of stream) {
    if (kind === 1) cp.addBump(row.lat, row.lon);
    else out.push(...cp.update(row));
  }
  return out.concat(cp.finish());
}
