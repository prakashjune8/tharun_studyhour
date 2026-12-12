/**
 * ScholasticPulse V4 — PyWebView Bridge Client & Utilities
 */

export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function showToast(message, kind = "info") {
  const rack = document.getElementById("toast-rack");
  if (!rack) return;
  const el = document.createElement("div");
  el.className = `toast ${kind === "ok" ? "ok" : kind === "err" ? "err" : ""}`;
  el.textContent = message;
  rack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateY(6px)";
    setTimeout(() => el.remove(), 220);
  }, 3400);
}

/**
 * Wait briefly for pywebview to inject window.pywebview.api on startup.
 */
export function waitForPyWebView(timeoutMs = 3000) {
  return new Promise((resolve) => {
    if (window.pywebview && window.pywebview.api) {
      resolve(true);
      return;
    }
    const start = Date.now();
    const onReady = () => {
      window.removeEventListener("pywebviewready", onReady);
      resolve(true);
    };
    window.addEventListener("pywebviewready", onReady);
    const timer = setInterval(() => {
      if (window.pywebview && window.pywebview.api) {
        clearInterval(timer);
        window.removeEventListener("pywebviewready", onReady);
        resolve(true);
      } else if (Date.now() - start > timeoutMs) {
        clearInterval(timer);
        window.removeEventListener("pywebviewready", onReady);
        resolve(false);
      }
    }, 60);
  });
}

export async function callApi(method, ...args) {
  if (!window.pywebview || !window.pywebview.api || !window.pywebview.api[method]) {
    throw new Error(`Desktop bridge method "${method}" is unavailable.`);
  }
  const res = await window.pywebview.api[method](...args);
  if (res && res.ok === false) {
    throw new Error(res.error || `Action "${method}" failed.`);
  }
  return res ? res.data : res;
}
