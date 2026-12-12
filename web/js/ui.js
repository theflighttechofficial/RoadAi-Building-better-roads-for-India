// Small shared helpers for the pages: language toggle, danger levels, escaping, icons, map tiles.

import { applyI18n, lang, setLang, t } from "./i18n.js";

/** Wire every [data-lang] button, fill [data-i18n] text and keep aria-pressed in sync. */
export function mountI18n() {
  const sync = () => {
    for (const b of document.querySelectorAll("[data-lang]")) {
      b.setAttribute("aria-pressed", String(b.dataset.lang === lang()));
    }
  };
  for (const b of document.querySelectorAll("[data-lang]")) {
    b.addEventListener("click", () => { setLang(b.dataset.lang); sync(); });
  }
  applyI18n();
  sync();
}

/** Danger level 1..5 from the 0-100 score, using DANGER_BANDS from /api/config. */
export function dangerLevel(score, cfg) {
  const bands = cfg?.DANGER_BANDS ?? [20, 40, 60, 80];
  return 1 + bands.filter((b) => score >= b).length;
}

/** CSS colour for a hazard: status first (candidate grey, retired green), then danger level. */
export function hazardColour(h, cfg) {
  const css = getComputedStyle(document.documentElement);
  if (h.status === "retired") return css.getPropertyValue("--retired").trim();
  if (h.status !== "confirmed") return css.getPropertyValue("--candidate").trim();
  return css.getPropertyValue(`--d${dangerLevel(h.danger, cfg)}`).trim();
}

/** Danger chip HTML: colour, number and label together (never colour alone). */
export function dangerChip(h, cfg) {
  const level = dangerLevel(h.danger, cfg);
  const label = h.status === "confirmed" ? t(`danger.${level}`) : t(`status.${h.status}`);
  return `<span class="danger" data-level="${h.status === "confirmed" ? level : 0}" data-status="${esc(h.status)}">` +
    `<b>${h.danger}</b>${esc(label)}</span>`;
}

export function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export function icon(name, extra = "") {
  return `<svg class="icon ${extra}" aria-hidden="true" focusable="false"><use href="icons.svg#i-${name}"></use></svg>`;
}

export function fmtDate(t) {
  return new Date(t * 1000).toLocaleString(lang() === "ta" ? "ta-IN" : "en-IN", { dateStyle: "medium", timeStyle: "short" });
}

export function fmtNumber(n) {
  return new Intl.NumberFormat("en-IN").format(n);
}

/** OSM tiles; the CSS filter darkens them on dark pages (--tile-filter). */
export function addTiles(L, map) {
  return L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, className: "tiles-themed",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
}

/** Hazard type label from the camera label, defaulting to pothole. */
/** Name of a hazard type (pothole, speed_breaker, other) or, for old data, a camera label. */
export function typeName(label) {
  return t(`type.${["speed_breaker", "crack", "other"].includes(label) ? label : "pothole"}`);
}
