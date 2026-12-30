import { api } from "../api.js";
import { withBase } from "../config.js";
import { requireAuth } from "../auth.js";
import { initLayout } from "../common.js";
import {
  buildPropertyUrl,
  escapeHtml,
  formatDate,
  statusBadgeClass,
} from "../utils/formatting.js";
import { showInlineAlert, showToast } from "../utils/notifications.js";
import { renderPropertyCard } from "./property-card.js";

function wireTabs() {
  const btns = document.querySelectorAll(".tab-btn");
  btns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      btns.forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-panel").forEach((panel) => {
        panel.classList.toggle("hidden", panel.id !== target);
      });
    });
  });
}

async function loadFavourites() {
  const el = document.getElementById("favourites-list");
  try {
    const items = await api.get("/favourites");
    if (!items.length) {
      el.innerHTML = `
        <div class="empty-state" style="grid-column:1/-1;">
          <h3>No saved properties yet</h3>
          <p>Browse verified PGs and save your favourites to compare them later.</p>
          <a href="${withBase("/pages/search.html")}" class="btn btn-primary">Explore Stays</a>
        </div>`;
      return;
    }
    el.innerHTML = items
      .map(
        (prop) => `
        <div>
          ${renderPropertyCard(prop)}
          <button class="btn btn-danger btn-sm btn-block" style="margin-top:0.4rem;" data-remove-fav="${escapeHtml(prop.id)}">
            Remove from Favourites
          </button>
        </div>`
      )
      .join("");

    el.querySelectorAll("[data-remove-fav]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.del(`/favourites/${btn.dataset.removeFav}`);
          showToast("Removed from favourites.", "info");
          await loadFavourites();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  } catch (err) {
    el.innerHTML = `<div class="alert alert-error" style="grid-column:1/-1;">${escapeHtml(err.message)}</div>`;
  }
}

async function loadEnquiries() {
  const el = document.getElementById("enquiries-list");
  try {
    const items = await api.get("/enquiries/me");
    if (!items.length) {
      el.innerHTML = `
        <div class="empty-state">
          <h3>No enquiries sent yet</h3>
          <p>Once you enquire about a property, you can track its status here.</p>
          <a href="${withBase("/pages/search.html")}" class="btn btn-primary">Find Properties</a>
        </div>`;
      return;
    }
    el.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Property</th>
              <th>Message</th>
              <th>Status</th>
              <th>Sent</th>
            </tr>
          </thead>
          <tbody>
            ${items
              .map(
                (e) => `
                <tr>
                  <td>
                    <a href="${escapeHtml(buildPropertyUrl(e.property_slug))}"><strong>${escapeHtml(e.property_name)}</strong></a>
                    <div class="form-hint">${escapeHtml(e.property_locality)}, ${escapeHtml(e.property_city)}</div>
                  </td>
                  <td>${escapeHtml(e.message)}</td>
                  <td><span class="badge ${statusBadgeClass(e.status)}">${escapeHtml(e.status)}</span></td>
                  <td>${escapeHtml(formatDate(e.created_at))}</td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;
  } catch (err) {
    el.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

function wireProfileForm(profile) {
  const form = document.getElementById("profile-form");
  form.elements.full_name.value = profile.full_name || "";
  form.elements.phone.value = profile.phone || "";
  form.elements.email.value = profile.email || "";

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    showInlineAlert("profile-alert", "");
    try {
      await api.patch("/users/me", {
        full_name: form.elements.full_name.value.trim(),
        phone: form.elements.phone.value.trim(),
      });
      showInlineAlert("profile-alert", "Profile updated.", "success");
      showToast("Profile saved.", "success");
    } catch (err) {
      showInlineAlert("profile-alert", err.message, "error");
    }
  });
}

(async function init() {
  const { appName } = await initLayout();
  document.title = `My Account — ${appName}`;
  const profile = await requireAuth(["customer", "owner", "admin"]);
  if (!profile) return;

  document.getElementById("user-greeting").textContent = `Welcome, ${profile.full_name}`;
  wireTabs();
  wireProfileForm(profile);
  await Promise.all([loadFavourites(), loadEnquiries()]);
})();
