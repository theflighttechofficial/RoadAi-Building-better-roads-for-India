// Geometry helpers. Mirror of bumpahead/geo.py — same formulas, metres and degrees.

export const EARTH_RADIUS_M = 6371008.8;
const RAD = Math.PI / 180;

export function haversineM(lat1, lon1, lat2, lon2) {
  const p1 = lat1 * RAD, p2 = lat2 * RAD;
  const dp = p2 - p1, dl = (lon2 - lon1) * RAD;
  const a = Math.sin(dp / 2) * Math.sin(dp / 2) +
    Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) * Math.sin(dl / 2);
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(a)));
}

export function bearingDeg(lat1, lon1, lat2, lon2) {
  const p1 = lat1 * RAD, p2 = lat2 * RAD, dl = (lon2 - lon1) * RAD;
  const y = Math.sin(dl) * Math.cos(p2);
  const x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  return (Math.atan2(y, x) / RAD + 360) % 360;
}

// Python's % on floats takes the sign of the divisor; JS keeps the sign of the dividend.
function pmod(a, n) { return ((a % n) + n) % n; }

export function headingDiff(a, b) {
  const d = Math.abs(pmod(a - b, 360));
  return d > 180 ? 360 - d : d;
}

export function interpHeading(h0, h1, f) {
  if (h0 == null) return h1;
  if (h1 == null) return h0;
  const d = pmod(h1 - h0 + 540, 360) - 180;
  return pmod(h0 + f * d + 360, 360);
}

export function toLocalXY(lat0, lon0, lat, lon) {
  const x = (lon - lon0) * RAD * Math.cos(lat0 * RAD) * EARTH_RADIUS_M;
  const y = (lat - lat0) * RAD * EARTH_RADIUS_M;
  return [x, y];
}

/** Distance from point P to segment AB in a local x/y plane (metres). */
export function pointSegmentXY(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay;
  const seg2 = dx * dx + dy * dy;
  const f = seg2 === 0 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / seg2));
  return Math.hypot(px - (ax + f * dx), py - (ay + f * dy));
}
