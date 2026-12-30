import { api } from "../api.js";
import { withBase } from "../config.js";
import { initLayout } from "../common.js";
import { escapeHtml } from "../utils/formatting.js";
import { setCanonical, setStructuredData } from "../utils/seo.js";
import { renderPropertyCard } from "./property-card.js";

function wireHeroSearch() {
  const form = document.getElementById("hero-search-form");
  if (!form) return;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const params = new URLSearchParams();
    const fd = new FormData(form);
    for (const [key, value] of fd.entries()) {
      const cleaned = String(value).trim();
      if (cleaned) params.set(key, cleaned);
    }
    window.location.href = `${withBase("/pages/search.html")}?${params.toString()}`;
  });
}

async function loadLocalities() {
  const container = document.getElementById("popular-localities");
  const select = document.getElementById("hero-locality");
  if (!container && !select) return;

  try {
    const locations = await api.get("/locations?city=Barasat", false);
    if (select) {
      locations.forEach((loc) => {
        const opt = document.createElement("option");
        opt.value = loc.locality;
        opt.textContent = loc.locality;
        select.appendChild(opt);
      });
    }

    if (container) {
      const popular = locations.filter((l) => l.is_popular);
      if (popular.length === 0) {
        container.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><p>No localities configured yet.</p></div>`;
        return;
      }
      container.innerHTML = popular
        .map(
          (loc) => `
          <a class="locality-card" href="${withBase("/pages/search.html")}?city=${encodeURIComponent(loc.city)}&locality=${encodeURIComponent(loc.locality)}">
            <strong>${escapeHtml(loc.locality)}</strong>
            <span>${escapeHtml(loc.landmark || loc.city)}</span>
          </a>`
        )
        .join("");
    }
  } catch {
    if (container) {
      container.innerHTML = `<div class="alert alert-error" style="grid-column:1/-1;">Unable to load Barasat localities right now. Ensure the backend server is running.</div>`;
    }
  }
}

async function loadFeaturedProperties() {
  const container = document.getElementById("featured-listings");
  if (!container) return;

  try {
    const properties = await api.get("/properties/featured?city=Barasat&limit=6", false);
    if (!properties.length) {
      container.innerHTML = `
        <div class="empty-state" style="grid-column: 1 / -1;">
          <h3>No Approved Listings Yet in Barasat</h3>
          <p>We only display genuine, admin-verified properties. Are you a PG owner or landlord in Barasat? List your property for free and reach students and working professionals directly.</p>
          <a href="${withBase("/pages/register.html")}?role=owner" class="btn btn-primary">List Your Property</a>
        </div>`;
      return;
    }
    container.innerHTML = properties.map(renderPropertyCard).join("");
  } catch {
    container.innerHTML = `
      <div class="alert alert-error" style="grid-column: 1 / -1;">
        Could not load listings from the server. Please verify the API is running and try again.
      </div>`;
  }
}

(async function init() {
  const { appName } = await initLayout();
  document.title = `${appName} — PG & Rental Rooms in Barasat, West Bengal`;
  const origin = window.location.origin;
  setCanonical(`${origin}${withBase("/")}`);
  setStructuredData("ld-website", {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: appName,
    url: `${origin}${withBase("/")}`,
    potentialAction: {
      "@type": "SearchAction",
      target: `${origin}${withBase("/pages/search.html")}?q={search_term_string}`,
      "query-input": "required name=search_term_string",
    },
  });
  wireHeroSearch();
  await Promise.all([loadLocalities(), loadFeaturedProperties()]);
})();
