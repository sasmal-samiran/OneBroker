import { CONFIG, loadPublicConfig, withBase } from "./config.js";
import { dashboardPathForRole, fetchCurrentProfile, getSession, signOut } from "./auth.js";
import { escapeHtml } from "./utils/formatting.js";

function rewriteFragmentLinks(container) {
  container.querySelectorAll('a[href^="/"]').forEach((link) => {
    link.setAttribute("href", withBase(link.getAttribute("href")));
  });
}

async function loadFragment(targetId, url) {
  const target = document.getElementById(targetId);
  if (!target) return;
  const res = await fetch(withBase(url));
  if (res.ok) {
    target.innerHTML = await res.text();
    rewriteFragmentLinks(target);
  }
}

function applyBrandName(appName) {
  const name = appName || CONFIG.DEFAULT_APP_NAME;
  document.querySelectorAll("[data-brand-name]").forEach((el) => {
    el.textContent = name;
  });
  const yearEl = document.getElementById("footer-year");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
}

function setupMobileMenu() {
  const toggle = document.getElementById("nav-toggle");
  const menu = document.getElementById("nav-menu");
  if (!toggle || !menu) return;
  toggle.addEventListener("click", () => {
    const isOpen = menu.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(isOpen));
  });
}

function highlightActiveNav() {
  const current = window.location.pathname;
  document.querySelectorAll(".nav-link").forEach((link) => {
    const href = new URL(link.href).pathname;
    if (href === current && !link.search) {
      link.classList.add("active");
    }
  });
}

function renderNavAuth(profile) {
  const container = document.getElementById("nav-auth-actions");
  if (!container) return;
  if (!profile) return;

  const dashUrl = dashboardPathForRole(profile.role);
  const label =
    profile.role === "admin"
      ? "Admin Panel"
      : profile.role === "owner"
        ? "Owner Dashboard"
        : "My Account";

  container.innerHTML = `
    <a class="btn btn-outline btn-sm" href="${escapeHtml(dashUrl)}">${escapeHtml(label)}</a>
    <button class="btn btn-primary btn-sm" type="button" id="nav-logout-btn">Log Out</button>
  `;

  document.getElementById("nav-logout-btn")?.addEventListener("click", async () => {
    await signOut();
    window.location.href = withBase("/index.html");
  });
}

/**
 * Load shared navbar & footer, apply runtime brand config, and return current profile (or null).
 */
export async function initLayout() {
  await Promise.all([
    loadFragment("site-navbar", "/components/navbar.html"),
    loadFragment("site-footer", "/components/footer.html"),
  ]);

  setupMobileMenu();
  highlightActiveNav();

  let appName = CONFIG.DEFAULT_APP_NAME;
  try {
    const pub = await loadPublicConfig();
    if (pub?.app_name) appName = pub.app_name;
  } catch {
    // Keep fallback title if API is temporarily unreachable.
  }
  applyBrandName(appName);

  const profile = getSession() ? await fetchCurrentProfile() : null;
  renderNavAuth(profile);
  return { profile, appName };
}
