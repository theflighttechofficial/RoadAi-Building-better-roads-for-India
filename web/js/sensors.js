// Motion and GPS capture. Both need a secure context (HTTPS or localhost).
// All times are unix seconds (float), so phone and server data line up.

import { bearingDeg, haversineM } from "./geo.js";

/** iOS asks for motion permission; it must be called from a user tap. */
export async function requestMotionPermission() {
  const DME = window.DeviceMotionEvent;
  if (DME && typeof DME.requestPermission === "function") {
    const state = await DME.requestPermission();
    if (state !== "granted") throw new Error("Motion sensor permission was refused");
  }
}

export class Sensors {
  /**
   * @param {{onMotion:(t:number,ax:number,ay:number,az:number)=>void,
   *          onGps:(fix:object)=>void, onGpsError?:(err:Error)=>void}} handlers
   */
  constructor(handlers) {
    this.h = handlers;
    this.watchId = null;
    this.prevFix = null;
    this.motionHandler = (e) => this.handleMotion(e);
  }

  start() {
    window.addEventListener("devicemotion", this.motionHandler);
    if (!("geolocation" in navigator)) throw new Error("This browser has no GPS access");
    this.watchId = navigator.geolocation.watchPosition(
      (pos) => this.handleGps(pos),
      (err) => this.h.onGpsError && this.h.onGpsError(err),
      { enableHighAccuracy: true, maximumAge: 0, timeout: 20000 },
    );
  }

  stop() {
    window.removeEventListener("devicemotion", this.motionHandler);
    if (this.watchId !== null) navigator.geolocation.clearWatch(this.watchId);
    this.watchId = null;
  }

  handleMotion(e) {
    const a = e.accelerationIncludingGravity;
    if (!a || a.x == null) return;
    const t = (e.timeStamp && performance.timeOrigin)
      ? (performance.timeOrigin + e.timeStamp) / 1000
      : Date.now() / 1000;
    this.h.onMotion(t, a.x, a.y, a.z);
  }

  handleGps(pos) {
    const c = pos.coords;
    const fix = {
      t: pos.timestamp / 1000,
      lat: c.latitude,
      lon: c.longitude,
      speed_mps: Number.isFinite(c.speed) ? c.speed : null,
      heading_deg: Number.isFinite(c.heading) ? c.heading : null,
      accuracy_m: Number.isFinite(c.accuracy) ? c.accuracy : null,
    };
    // Some phones leave speed or heading empty: work them out from the last fix.
    const p = this.prevFix;
    if (p && fix.t > p.t) {
      const d = haversineM(p.lat, p.lon, fix.lat, fix.lon);
      if (fix.speed_mps == null) fix.speed_mps = d / (fix.t - p.t);
      if (fix.heading_deg == null && d >= 3) fix.heading_deg = bearingDeg(p.lat, p.lon, fix.lat, fix.lon);
    }
    if (fix.heading_deg == null && p) fix.heading_deg = p.heading_deg;
    this.prevFix = fix;
    this.h.onGps(fix);
  }
}

/** Keep the screen on. Re-acquires the lock when the page becomes visible again. */
export class ScreenLock {
  constructor() {
    this.lock = null;
    this.wanted = false;
    document.addEventListener("visibilitychange", () => {
      if (this.wanted && document.visibilityState === "visible") this.acquire();
    });
  }

  async acquire() {
    this.wanted = true;
    if (!("wakeLock" in navigator)) return false;
    try {
      this.lock = await navigator.wakeLock.request("screen");
      return true;
    } catch {
      return false;
    }
  }

  release() {
    this.wanted = false;
    if (this.lock) this.lock.release();
    this.lock = null;
  }
}
