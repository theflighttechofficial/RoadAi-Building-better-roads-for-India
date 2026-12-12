// Registers the service worker and shows an "update available" toast when a new version is
// waiting. The rider is never interrupted: the toast only appears, and the page only reloads
// when someone taps it. On the ride screen pass { quiet: () => riding } to hold the toast
// until the ride is stopped.

import { t } from "./i18n.js";

let waiting = null;

function showToast() {
  if (document.getElementById("update-toast")) return;
  const bar = document.createElement("div");
  bar.id = "update-toast";
  bar.className = "toast";
  bar.setAttribute("role", "status");
  const text = document.createElement("span");
  text.textContent = t("update.available");
  const btn = document.createElement("button");
  btn.className = "btn btn-small";
  btn.type = "button";
  btn.textContent = t("update.reload");
  btn.addEventListener("click", () => waiting && waiting.postMessage("skip-waiting"));
  bar.append(text, btn);
  document.body.append(bar);
}

/** Register sw.js. `quiet()` returning true delays the toast (e.g. while riding). */
export function registerPwa({ quiet = () => false } = {}) {
  if (!("serviceWorker" in navigator)) return;
  const offer = (worker) => {
    waiting = worker;
    const tryShow = () => (quiet() ? setTimeout(tryShow, 5000) : showToast());
    tryShow();
  };
  navigator.serviceWorker.register("/sw.js").then((reg) => {
    if (reg.waiting && navigator.serviceWorker.controller) offer(reg.waiting);
    reg.addEventListener("updatefound", () => {
      const worker = reg.installing;
      worker?.addEventListener("statechange", () => {
        if (worker.state === "installed" && navigator.serviceWorker.controller) offer(worker);
      });
    });
  }).catch((err) => console.warn("service worker not registered:", err.message));

  let reloaded = false;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (reloaded) return;
    reloaded = true;
    window.location.reload();
  });
}
