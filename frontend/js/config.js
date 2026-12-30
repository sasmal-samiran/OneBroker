// Public frontend configuration (never place secret keys here).
// Override window.APP_API_BASE_URL before loading modules in production deployment if needed.
const isLocalHost =
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1";

export const CONFIG = {
  API_BASE_URL:
    window.APP_API_BASE_URL ||
    (isLocalHost ? "http://127.0.0.1:8000/api" : "/api"),
  DEFAULT_APP_NAME: "PG & Rental Marketplace",
  DEFAULT_CITY: "Barasat",
};

let publicConfigPromise = null;

/**
 * Fetch non-secret runtime config (brand name, Supabase URL & anon key) from FastAPI.
 */
export async function loadPublicConfig() {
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
