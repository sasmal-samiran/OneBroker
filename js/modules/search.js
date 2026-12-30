import { api } from "../api.js";
import { initLayout } from "../common.js";
import { categoryLabel, escapeHtml } from "../utils/formatting.js";
import { setCanonical, setMeta } from "../utils/seo.js";
import { renderPropertyCard } from "./property-card.js";

const form = document.getElementById("search-filter-form");
const resultsEl = document.getElementById("search-results");
const countEl = document.getElementById("results-count");
const paginationEl = document.getElementById("pagination");
const sortSelect = document.getElementById("sort-select");
const filterPanel = document.getElementById("filter-panel");
const mobileToggleBtn = document.getElementById("mobile-filter-toggle");
const mobileQInput = document.getElementById("mobile-q-input");
const activeFilterBadge = document.getElementById("active-filter-badge");

function setFilterDrawerOpen(open) {
  if (!filterPanel || !mobileToggleBtn) return;
  filterPanel.classList.toggle("open", open);
  mobileToggleBtn.setAttribute("aria-expanded", String(open));
}

function updateActiveFilterBadge(params) {
  if (!activeFilterBadge) return;
  let count = 0;
  for (const key of ["q", "city", "locality", "category", "gender_preference", "room_type", "food_availability", "min_rent", "max_rent"]) {
    if (params.get(key)?.trim()) count += 1;
  }
  count += params.getAll("amenity").length;
  activeFilterBadge.textContent = String(count);
  activeFilterBadge.classList.toggle("hidden", count === 0);
}

function getCurrentParams() {
  return new URLSearchParams(window.location.search);
}

function populateFormFromParams(params) {
  for (const field of ["q", "city", "locality", "category", "gender_preference", "room_type", "food_availability", "min_rent", "max_rent"]) {
    const el = form?.elements?.[field];
    if (el) el.value = params.get(field) || "";
  }
  if (sortSelect) sortSelect.value = params.get("sort") || "newest";
  if (mobileQInput) mobileQInput.value = params.get("q") || "";

  const selectedAmenities = new Set(params.getAll("amenity"));
  document.querySelectorAll('input[name="amenity"]').forEach((checkbox) => {
    checkbox.checked = selectedAmenities.has(checkbox.value);
  });
  updateActiveFilterBadge(params);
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
  if (mobileQInput) mobileQInput.value = "";
  const clean = new URLSearchParams({ page: "1", page_size: "12" });
  updateActiveFilterBadge(clean);
  window.history.pushState({}, "", `?${clean.toString()}`);
  setFilterDrawerOpen(false);
  runSearch(clean);
}

(async function init() {
  const { appName } = await initLayout();
  const initialParams = getCurrentParams();
  const loc = initialParams.get("locality");
  const cat = initialParams.get("category");
  const city = initialParams.get("city") || "Barasat";
  const labelParts = [
    cat ? categoryLabel(cat) : "PG & Rental Rooms",
    loc ? `in ${loc}, ${city}` : `in ${city}`,
  ];
  const heading = labelParts.join(" ");
  document.title = `${heading} — ${appName}`;
  setMeta("name", "description", `Browse verified ${heading.toLowerCase()}. Filter by rent budget, room type, gender preference, food availability, and amenities on ${appName}.`);
  setCanonical(window.location.href.split("#")[0]);

  await loadFilterOptions();
  if (!initialParams.has("page_size")) initialParams.set("page_size", "12");
  if (!initialParams.has("page")) initialParams.set("page", "1");
  populateFormFromParams(initialParams);

  form?.addEventListener("submit", (event) => {
    event.preventDefault();
    const params = buildParamsFromForm(1);
    if (mobileQInput) mobileQInput.value = params.get("q") || "";
    updateActiveFilterBadge(params);
    window.history.pushState({}, "", `?${params.toString()}`);
    setFilterDrawerOpen(false);
    runSearch(params);
  });

  mobileToggleBtn?.addEventListener("click", () => {
    setFilterDrawerOpen(!filterPanel?.classList.contains("open"));
  });

  document.getElementById("filter-close-btn")?.addEventListener("click", () => {
    setFilterDrawerOpen(false);
  });

  mobileQInput?.addEventListener("input", () => {
    if (form?.elements?.q) form.elements.q.value = mobileQInput.value;
  });

  const runQuickSearch = () => {
    if (form?.elements?.q && mobileQInput) {
      form.elements.q.value = mobileQInput.value;
    }
    const params = buildParamsFromForm(1);
    updateActiveFilterBadge(params);
    window.history.pushState({}, "", `?${params.toString()}`);
    setFilterDrawerOpen(false);
    runSearch(params);
  };

  document.getElementById("mobile-search-btn")?.addEventListener("click", runQuickSearch);

  mobileQInput?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      runQuickSearch();
    }
  });

  document.getElementById("reset-filters-btn")?.addEventListener("click", resetFilters);
  sortSelect?.addEventListener("change", () => {
    const params = buildParamsFromForm(1);
    window.history.pushState({}, "", `?${params.toString()}`);
    runSearch(params);
  });

  await runSearch(initialParams);
})();
