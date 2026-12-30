import { api } from "../api.js";
import { requireAuth } from "../auth.js";
import { initLayout } from "../common.js";
import { escapeHtml } from "../utils/formatting.js";
import { showInlineAlert, showToast } from "../utils/notifications.js";

let currentPropertyId = null;

async function loadReferenceOptions() {
  const [locations, amenities] = await Promise.all([
    api.get("/locations?city=Barasat", false),
    api.get("/amenities", false),
  ]);

  const localitySelect = document.getElementById("prop-locality-select");
  locations.forEach((loc) => {
    const opt = document.createElement("option");
    opt.value = loc.locality;
    opt.dataset.locationId = loc.id;
    opt.textContent = loc.locality;
    localitySelect.appendChild(opt);
  });

  const amenityBox = document.getElementById("prop-amenities");
  amenityBox.innerHTML = amenities
    .map(
      (a) => `
      <label class="checkbox-item">
        <input type="checkbox" name="amenity_slugs" value="${escapeHtml(a.slug)}" />
        <span>${escapeHtml(a.name)}</span>
      </label>`
    )
    .join("");
}

function renderImages(images) {
  const grid = document.getElementById("image-manager-grid");
  if (!images?.length) {
    grid.innerHTML = `<p class="muted">No photos uploaded yet. Upload clear room, bathroom, and building images (JPEG/PNG/WebP, max 5 MB each).</p>`;
    return;
  }
  grid.innerHTML = images
    .map(
      (img) => `
      <div class="image-manager-item">
        <img src="${escapeHtml(img.url)}" alt="${escapeHtml(img.alt_text || "Property image")}" />
        <div class="image-manager-actions">
          ${img.is_primary ? `<span class="badge badge-success">Primary Photo</span>` : `<button type="button" class="btn btn-outline btn-sm" data-primary="${escapeHtml(img.id)}">Set Primary</button>`}
          <button type="button" class="btn btn-danger btn-sm" data-delete-img="${escapeHtml(img.id)}">Delete</button>
        </div>
      </div>`
    )
    .join("");

  grid.querySelectorAll("[data-primary]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.patch(`/owners/properties/${currentPropertyId}/images/${btn.dataset.primary}/primary`, {});
        showToast("Primary image updated.", "success");
        await refreshImages();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  grid.querySelectorAll("[data-delete-img]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!window.confirm("Delete this photo?")) return;
      try {
        await api.del(`/owners/properties/${currentPropertyId}/images/${btn.dataset.deleteImg}`);
        showToast("Image deleted.", "info");
        await refreshImages();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

async function refreshImages() {
  const slug = new URLSearchParams(window.location.search).get("slug");
  if (!slug) return;
  const prop = await api.get(`/properties/${encodeURIComponent(slug)}`);
  renderImages(prop.images);
}

async function loadExistingProperty(slug, form) {
  const prop = await api.get(`/properties/${encodeURIComponent(slug)}`);
  currentPropertyId = prop.id;
  document.getElementById("page-title").textContent = `Edit Property: ${prop.name}`;
  document.getElementById("submit-btn").textContent = "Save Changes";
  document.getElementById("image-section").classList.remove("hidden");

  for (const field of [
    "name",
    "category",
    "description",
    "address",
    "city",
    "state",
    "pincode",
    "landmark",
    "monthly_rent",
    "security_deposit",
    "room_type",
    "gender_preference",
    "food_availability",
    "available_beds",
    "rules",
  ]) {
    if (form.elements[field]) form.elements[field].value = prop[field] ?? "";
  }
  form.elements.locality.value = prop.locality || "";

  const chosen = new Set((prop.amenities || []).map((a) => a.slug));
  form.querySelectorAll('input[name="amenity_slugs"]').forEach((cb) => {
    cb.checked = chosen.has(cb.value);
  });

  renderImages(prop.images);
}

function wireImageUpload() {
  const form = document.getElementById("image-upload-form");
  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentPropertyId) return;
    showInlineAlert("image-alert", "");
    const btn = document.getElementById("upload-img-btn");
    btn.disabled = true;
    try {
      const fd = new FormData(form);
      await api.upload(`/owners/properties/${currentPropertyId}/images`, fd);
      form.reset();
      showToast("Photo uploaded.", "success");
      await refreshImages();
    } catch (err) {
      showInlineAlert("image-alert", err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
}

(async function init() {
  const { appName } = await initLayout();
  document.title = `Add / Edit Property — ${appName}`;
  const profile = await requireAuth(["owner", "admin"]);
  if (!profile) return;

  const form = document.getElementById("property-form");
  await loadReferenceOptions();

  const params = new URLSearchParams(window.location.search);
  const slug = params.get("slug");
  if (slug) {
    try {
      await loadExistingProperty(slug, form);
    } catch (err) {
      showInlineAlert("property-alert", err.message, "error");
    }
  }

  wireImageUpload();

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showInlineAlert("property-alert", "");
    const btn = document.getElementById("submit-btn");
    btn.disabled = true;

    const fd = new FormData(form);
    const localitySelect = document.getElementById("prop-locality-select");
    const selectedOpt = localitySelect.options[localitySelect.selectedIndex];

    const payload = {
      name: String(fd.get("name")).trim(),
      category: String(fd.get("category")),
      description: String(fd.get("description") || "").trim() || null,
      address: String(fd.get("address")).trim(),
      locality: String(fd.get("locality")).trim(),
      location_id: selectedOpt?.dataset?.locationId || null,
      city: String(fd.get("city")).trim(),
      state: String(fd.get("state")).trim(),
      pincode: String(fd.get("pincode") || "").trim() || null,
      landmark: String(fd.get("landmark") || "").trim() || null,
      monthly_rent: String(fd.get("monthly_rent")),
      security_deposit: String(fd.get("security_deposit") || "0"),
      room_type: String(fd.get("room_type")),
      gender_preference: String(fd.get("gender_preference")),
      food_availability: String(fd.get("food_availability")),
      available_beds: Number(fd.get("available_beds")),
      rules: String(fd.get("rules") || "").trim() || null,
      amenity_slugs: fd.getAll("amenity_slugs").map(String),
    };

    try {
      if (currentPropertyId) {
        const updated = await api.patch(`/owners/properties/${currentPropertyId}`, payload);
        showInlineAlert("property-alert", `Saved! Current verification status: ${updated.verification_status}.`, "success");
        showToast("Property updated.", "success");
      } else {
        const created = await api.post("/owners/properties", payload);
        currentPropertyId = created.id;
        window.history.replaceState({}, "", `?id=${encodeURIComponent(created.id)}&slug=${encodeURIComponent(created.slug)}`);
        document.getElementById("image-section").classList.remove("hidden");
        document.getElementById("page-title").textContent = `Edit Property: ${created.name}`;
        document.getElementById("submit-btn").textContent = "Save Changes";
        renderImages([]);
        showInlineAlert(
          "property-alert",
          "Property submitted for admin review! You can now upload photos below.",
          "success"
        );
        showToast("Property created.", "success");
      }
    } catch (err) {
      showInlineAlert("property-alert", err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
})();
