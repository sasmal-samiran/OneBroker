import { CONFIG, loadPublicConfig, withBase } from "./config.js";

const SESSION_KEY = "pg_marketplace_session";
const PROFILE_KEY = "pg_marketplace_profile";

export function getSession() {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(session) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(session));
}

export function clearSession() {
  localStorage.removeItem(SESSION_KEY);
  localStorage.removeItem(PROFILE_KEY);
}

export function getCachedProfile() {
  try {
    const raw = localStorage.getItem(PROFILE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function saveProfile(profile) {
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
}

async function supabaseAuthFetch(endpoint, body, token = null) {
  const pub = await loadPublicConfig();
  if (!pub.supabase_url || !pub.supabase_anon_key) {
    throw new Error("Authentication service is not configured.");
  }
  const headers = {
    apikey: pub.supabase_anon_key,
    "Content-Type": "application/json",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${pub.supabase_url}/auth/v1${endpoint}`, {
    method: "POST",
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  const text = await res.text();
  const data = text ? JSON.parse(text) : {};
  if (!res.ok) {
    throw new Error(data.msg || data.error_description || data.message || "Authentication failed.");
  }
  return data;
}

export async function syncProfile({ full_name = null, phone = null, account_type = "customer" } = {}) {
  const session = getSession();
  if (!session?.access_token) throw new Error("Not signed in.");

  const res = await fetch(`${CONFIG.API_BASE_URL}/auth/sync`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.access_token}`,
    },
    body: JSON.stringify({ full_name, phone, account_type }),
  });

  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || "Could not initialize user profile.");
  }
  saveProfile(data);
  return data;
}

export async function fetchCurrentProfile({ trySync = false } = {}) {
  const session = getSession();
  if (!session?.access_token) return null;

  let res = await fetch(`${CONFIG.API_BASE_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${session.access_token}` },
  });

  if (res.status === 401 && session.refresh_token) {
    const refreshed = await refreshSession();
    if (!refreshed?.access_token) return null;
    res = await fetch(`${CONFIG.API_BASE_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${refreshed.access_token}` },
    });
  }

  if (res.status === 404 && trySync) {
    return syncProfile();
  }
  if (!res.ok) {
    if (res.status === 401 || res.status === 403) clearSession();
    return null;
  }

  const profile = await res.json();
  saveProfile(profile);
  return profile;
}

export async function refreshSession() {
  const session = getSession();
  if (!session?.refresh_token) return null;
  try {
    const data = await supabaseAuthFetch("/token?grant_type=refresh_token", {
      refresh_token: session.refresh_token,
    });
    if (data?.access_token) {
      saveSession(data);
      return data;
    }
    return null;
  } catch {
    clearSession();
    return null;
  }
}

export async function signUp({ email, password, fullName, phone, accountType }) {
  const data = await supabaseAuthFetch("/signup", {
    email,
    password,
    data: { full_name: fullName },
  });

  if (data?.access_token) {
    saveSession(data);
    const profile = await syncProfile({
      full_name: fullName,
      phone: phone || null,
      account_type: accountType === "owner" ? "owner" : "customer",
    });
    return { needsEmailConfirmation: false, profile };
  }

  return { needsEmailConfirmation: true, profile: null };
}

export async function signIn({ email, password }) {
  const data = await supabaseAuthFetch("/token?grant_type=password", {
    email,
    password,
  });
  saveSession(data);
  const profile = await fetchCurrentProfile({ trySync: true });
  return profile;
}

export async function signOut() {
  const session = getSession();
  if (session?.access_token) {
    try {
      await supabaseAuthFetch("/logout", null, session.access_token);
    } catch {
      // Clear local session even if remote token already expired.
    }
  }
  clearSession();
}

export function dashboardPathForRole(role) {
  if (role === "admin") return withBase("/pages/admin-dashboard.html");
  if (role === "owner") return withBase("/pages/owner-dashboard.html");
  return withBase("/pages/customer-dashboard.html");
}

export async function requireAuth(allowedRoles = null) {
  const profile = await fetchCurrentProfile({ trySync: true });
  if (!profile) {
    const next = encodeURIComponent(window.location.pathname + window.location.search);
    window.location.replace(`${withBase("/pages/login.html")}?next=${next}`);
    return null;
  }
  if (allowedRoles && !allowedRoles.includes(profile.role)) {
    window.location.replace(dashboardPathForRole(profile.role));
    return null;
  }
  return profile;
}
