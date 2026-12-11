// Warning distance and trigger logic. Mirror of bumpahead/warn.py (see the rules there).
// Checked against tests/fixtures/warn_cases.json in web/tests.html. Change both or neither.

import { bearingDeg, haversineM, headingDiff, toLocalXY } from "./geo.js";

const PARAM_KEYS = [
  "T_REACT", "A_DECEL", "GPS_BUFFER_M", "D_MIN_M", "SPEED_SMOOTH_S", "AHEAD_BEARING_DEG",
  "SAME_DIRECTION_DEG", "WARN_COOLDOWN_S", "SIDE_BAND_M", "SIDE_MAX_ACCURACY_M", "SPEED_GATE_KMH",
];
const TYPE_BY_LABEL = { pothole: "pothole", speed_breaker: "speedbreaker", crack: "rough" };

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
        lat: fix.lat, lon: fix.lon, clips: clipNames(this.lang, h.label, side),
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
