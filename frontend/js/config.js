// Public frontend configuration (never place secret keys here).
// Works locally (http://127.0.0.1:5500), on GitHub Pages (/OneBroker/), and on Cloudflare Pages (/).
const isLocalHost =
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1";

function detectAppBase() {
  if (typeof window.APP_BASE_PATH === "string") {
    return window.APP_BASE_PATH.replace(/\/+$/, "");
  }
  if (window.location.hostname.endsWith("github.io")) {
    const firstSegment = window.location.pathname.split("/").filter(Boolean)[0];
    return firstSegment ? `/${firstSegment}` : "";
  }
  return "";
}

export const APP_BASE = detectAppBase();

/** Prefix a root-relative app path with APP_BASE (e.g. /OneBroker on GitHub Pages). */
export function withBase(path) {
  if (!path || /^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith("/") ? path : `/${path}`;
  if (APP_BASE && normalized.startsWith(`${APP_BASE}/`)) return normalized;
  return `${APP_BASE}${normalized}`;
}

export const CONFIG = {
  // Set this to your live Render URL once deployed, e.g. "https://onebroker-api.onrender.com/api"
  PRODUCTION_API_BASE_URL: "",
  API_BASE_URL:
    window.APP_API_BASE_URL ||
    (isLocalHost ? "http://127.0.0.1:8000/api" : ""),
  DEFAULT_APP_NAME: "OneBroker",
  DEFAULT_CITY: "Barasat",
};

if (!CONFIG.API_BASE_URL && CONFIG.PRODUCTION_API_BASE_URL) {
  CONFIG.API_BASE_URL = CONFIG.PRODUCTION_API_BASE_URL.replace(/\/+$/, "");
}

let publicConfigPromise = null;

/**
 * Fetch non-secret runtime config (brand name, Supabase URL & anon key) from FastAPI.
 */
export async function loadPublicConfig() {
  if (!CONFIG.API_BASE_URL) {
    throw new Error("Backend API URL is not configured yet. Deploy backend on Render and set PRODUCTION_API_BASE_URL in frontend/js/config.js.");
  }
  if (!publicConfigPromise) {
    publicConfigPromise = fetch(`${CONFIG.API_BASE_URL}/config/public`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load public configuration.");
        return res.json();
      })
      .catch((err) => {
        publicConfigPromise = null;
        throw err;
      });
  }
  return publicConfigPromise;
}
