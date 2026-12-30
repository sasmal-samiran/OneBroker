import { api } from "../api.js";
import { initLayout } from "../common.js";
import { escapeHtml } from "../utils/formatting.js";
import { renderPropertyCard } from "./property-card.js";

const form = document.getElementById("search-filter-form");
const resultsEl = document.getElementById("search-results");
const countEl = document.getElementById("results-count");
const paginationEl = document.getElementById("pagination");
const sortSelect = document.getElementById("sort-select");

function getCurrentParams() {
  return new URLSearchParams(window.location.search);
}

function populateFormFromParams(params) {
  for (const field of ["q", "city", "locality", "category", "gender_preference", "room_type", "food_availability", "min_rent", "max_rent"]) {
    const el = form?.elements?.[field];
    if (el) el.value = params.get(field) || "";
  }
  if (sortSelect) sortSelect.value = params.get("sort") || "newest";

  const selectedAmenities = new Set(params.getAll("amenity"));
  document.querySelectorAll('input[name="amenity"]').forEach((checkbox) => {
    checkbox.checked = selectedAmenities.has(checkbox.value);
  });
}

function buildParamsFromForm(page = 1) {
  const params = new URLSearchParams();
  const fd = new FormData(form);
  for (const [key, value] of fd.entries()) {
    const cleaned = String(value).trim();
    if (!cleaned) continue;
    if (key === "amenity") {
      params.append("amenity", cleaned);
    } else {
      params.set(key, cleaned);
    }
  }
  if (sortSelect?.value && sortSelect.value !== "newest") {
    params.set("sort", sortSelect.value);
  }
  params.set("page", String(page));
  params.set("page_size", "12");
  return params;
}

async function loadFilterOptions() {
  const localitySelect = document.getElementById("filter-locality");
  const amenitiesBox = document.getElementById("filter-amenities");

  try {
    const [locations, amenities] = await Promise.all([
      api.get("/locations?city=Barasat", false),
      api.get("/amenities", false),
    ]);
    if (localitySelect) {
      locations.forEach((loc) => {
        const opt = document.createElement("option");
        opt.value = loc.locality;
        opt.textContent = loc.locality;
        localitySelect.appendChild(opt);
      });
    }
    if (amenitiesBox) {
      amenitiesBox.innerHTML = amenities
        .map(
          (a) => `
          <label class="checkbox-item">
            <input type="checkbox" name="amenity" value="${escapeHtml(a.slug)}" />
            <span>${escapeHtml(a.name)}</span>
          </label>`
        )
        .join("");
    }
  } catch {
    if (amenitiesBox) {
      amenitiesBox.innerHTML = `<span class="form-hint">Unable to load amenities right now.</span>`;
    }
  }
}

function renderPagination(page, totalPages) {
  if (!paginationEl) return;
  if (totalPages <= 1) {
    paginationEl.innerHTML = "";
    return;
  }

  const buttons = [];
  if (page > 1) {
    buttons.push(`<button class="btn btn-outline btn-sm" data-page="${page - 1}">Previous</button>`);
  }
  buttons.push(`<span class="muted" style="font-size:0.875rem;">Page ${page} of ${totalPages}</span>`);
  if (page < totalPages) {
    buttons.push(`<button class="btn btn-outline btn-sm" data-page="${page + 1}">Next</button>`);
  }

  paginationEl.innerHTML = buttons.join("");
  paginationEl.querySelectorAll("button[data-page]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextParams = buildParamsFromForm(Number(btn.dataset.page));
      window.history.pushState({}, "", `?${nextParams.toString()}`);
      runSearch(nextParams);
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });
}

async function runSearch(params) {
  if (!resultsEl) return;
  resultsEl.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><p>Searching verified listings...</p></div>`;

  try {
    const query = params.toString();
    const data = await api.get(`/search?${query}`, false);
    if (countEl) {
      countEl.textContent = `${data.total} listing${data.total === 1 ? "" : "s"} found`;
    }
    if (!data.items.length) {
      resultsEl.innerHTML = `
        <div class="empty-state" style="grid-column:1/-1;">
          <h3>No matching properties found</h3>
          <p>Try clearing some filters, adjusting your rent budget, or check back as new Barasat owners get verified.</p>
          <button type="button" class="btn btn-outline" id="empty-reset-btn">Clear Filters</button>
        </div>`;
      document.getElementById("empty-reset-btn")?.addEventListener("click", resetFilters);
      renderPagination(1, 0);
      return;
    }

    resultsEl.innerHTML = data.items.map(renderPropertyCard).join("");
    renderPagination(data.page, data.total_pages);
  } catch (err) {
    if (countEl) countEl.textContent = "Search unavailable";
    resultsEl.innerHTML = `<div class="alert alert-error" style="grid-column:1/-1;">${escapeHtml(err.message)}</div>`;
    renderPagination(1, 0);
  }
}

function resetFilters() {
  form.reset();
  if (sortSelect) sortSelect.value = "newest";
  const clean = new URLSearchParams({ page: "1", page_size: "12" });
  window.history.pushState({}, "", `?${clean.toString()}`);
  runSearch(clean);
}

(async function init() {
  const { appName } = await initLayout();
  document.title = `Search PG & Rental Rooms — ${appName}`;

  await loadFilterOptions();
  const initialParams = getCurrentParams();
  if (!initialParams.has("page_size")) initialParams.set("page_size", "12");
  if (!initialParams.has("page")) initialParams.set("page", "1");
  populateFormFromParams(initialParams);

  form?.addEventListener("submit", (event) => {
    event.preventDefault();
    const params = buildParamsFromForm(1);
    window.history.pushState({}, "", `?${params.toString()}`);
    runSearch(params);
  });

  document.getElementById("reset-filters-btn")?.addEventListener("click", resetFilters);
  sortSelect?.addEventListener("change", () => {
    const params = buildParamsFromForm(1);
    window.history.pushState({}, "", `?${params.toString()}`);
    runSearch(params);
  });

  await runSearch(initialParams);
})();
