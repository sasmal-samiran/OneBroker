import { CONFIG } from "./config.js";
import { getSession, refreshSession, clearSession } from "./auth.js";

function extractErrorMessage(payload, fallback) {
  if (!payload) return fallback;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    const first = payload.detail[0];
    return first.msg ? `${first.loc?.slice(-1)[0] || "Field"}: ${first.msg}` : fallback;
  }
  if (typeof payload.msg === "string") return payload.msg;
  if (typeof payload.error_description === "string") return payload.error_description;
  return fallback;
}

async function request(path, options = {}, retryOn401 = true) {
  if (!CONFIG.API_BASE_URL) {
    throw new Error("Backend API URL is not configured yet. Set PRODUCTION_API_BASE_URL in frontend/js/config.js once Render is deployed.");
  }
  const headers = new Headers(options.headers || {});
  const isFormData = options.body instanceof FormData;

  if (!isFormData && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const session = getSession();
  if (options.auth !== false && session?.access_token) {
    headers.set("Authorization", `Bearer ${session.access_token}`);
  }

  const response = await fetch(`${CONFIG.API_BASE_URL}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body
      ? isFormData
        ? options.body
        : JSON.stringify(options.body)
      : undefined,
  });

  if (response.status === 401 && retryOn401 && options.auth !== false && session?.refresh_token) {
    const refreshed = await refreshSession();
    if (refreshed?.access_token) {
      return request(path, options, false);
    }
    clearSession();
  }

  let data = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const err = new Error(extractErrorMessage(data, `Request failed (${response.status}).`));
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  get: (path, auth = true) => request(path, { method: "GET", auth }),
  post: (path, body, auth = true) => request(path, { method: "POST", body, auth }),
  patch: (path, body, auth = true) => request(path, { method: "PATCH", body, auth }),
  del: (path, auth = true) => request(path, { method: "DELETE", auth }),
  upload: (path, formData) => request(path, { method: "POST", body: formData, auth: true }),
};
