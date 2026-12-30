import { api } from "../api.js";
import { withBase } from "../config.js";
import { requireAuth } from "../auth.js";
import { initLayout } from "../common.js";
import {
  buildPropertyUrl,
  categoryLabel,
  escapeHtml,
  formatDate,
  formatINR,
  statusBadgeClass,
} from "../utils/formatting.js";
import { showInlineAlert, showToast } from "../utils/notifications.js";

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

async function loadProperties() {
  const el = document.getElementById("owner-properties");
  try {
    const data = await api.get("/owners/properties?page=1&page_size=50");
    if (!data.items.length) {
      el.innerHTML = `
        <div class="empty-state">
          <h3>You haven't listed a property yet</h3>
          <p>Submit your first PG, room, or flat. Once reviewed by our admin team, it will appear in public search.</p>
          <a href="${withBase("/pages/add-property.html")}" class="btn btn-primary">Add Property</a>
        </div>`;
      return;
    }

    el.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Property</th>
              <th>Status</th>
              <th>Rent (₹)</th>
              <th>Beds</th>
              <th>Available</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (p) => `
                <tr>
                  <td>
                    <a href="${escapeHtml(buildPropertyUrl(p.slug))}"><strong>${escapeHtml(p.name)}</strong></a>
                    <div class="form-hint">${escapeHtml(categoryLabel(p.category))} · ${escapeHtml(p.locality)}</div>
                  </td>
                  <td><span class="badge ${statusBadgeClass(p.verification_status)}">${escapeHtml(p.verification_status)}</span></td>
                  <td class="tabular"><input class="form-control" style="width:105px;" type="number" min="1" value="${escapeHtml(p.monthly_rent)}" data-rent="${escapeHtml(p.id)}" /></td>
                  <td><input class="form-control" style="width:70px;" type="number" min="0" value="${escapeHtml(p.available_beds)}" data-beds="${escapeHtml(p.id)}" /></td>
                  <td><input type="checkbox" ${p.is_available ? "checked" : ""} data-avail="${escapeHtml(p.id)}" aria-label="Available" /></td>
                  <td>
                    <div class="actions-inline">
                      <button class="btn btn-primary btn-sm" data-save="${escapeHtml(p.id)}">Save</button>
                      <a class="btn btn-outline btn-sm" href="${withBase("/pages/add-property.html")}?id=${encodeURIComponent(p.id)}&slug=${encodeURIComponent(p.slug)}">Edit / Photos</a>
                      ${p.verification_status !== "archived" ? `<button class="btn btn-danger btn-sm" data-archive="${escapeHtml(p.id)}">Archive</button>` : ""}
                    </div>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;

    el.querySelectorAll("[data-save]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.save;
        const rent = el.querySelector(`[data-rent="${id}"]`).value;
        const beds = el.querySelector(`[data-beds="${id}"]`).value;
        const avail = el.querySelector(`[data-avail="${id}"]`).checked;
        try {
          await api.patch(`/owners/properties/${id}/availability`, {
            monthly_rent: rent,
            available_beds: Number(beds),
            is_available: avail,
          });
          showToast("Rent and availability updated.", "success");
          await loadProperties();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    el.querySelectorAll("[data-archive]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!window.confirm("Archive this listing? It will be hidden from public search.")) return;
        try {
          await api.del(`/owners/properties/${btn.dataset.archive}`);
          showToast("Listing archived.", "info");
          await loadProperties();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  } catch (err) {
    el.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

async function loadEnquiries() {
  const el = document.getElementById("owner-enquiries");
  try {
    const items = await api.get("/owners/enquiries");
    if (!items.length) {
      el.innerHTML = `<div class="empty-state"><h3>No enquiries yet</h3><p>Customer enquiries for your approved properties will appear here.</p></div>`;
      return;
    }

    el.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Property</th>
              <th>Customer</th>
              <th>Message</th>
              <th>Status</th>
              <th>Update</th>
            </tr>
          </thead>
          <tbody>
            ${items
              .map(
                (e) => `
                <tr>
                  <td>
                    <a href="${escapeHtml(buildPropertyUrl(e.property_slug))}"><strong>${escapeHtml(e.property_name)}</strong></a>
                    <div class="form-hint">${escapeHtml(formatDate(e.created_at))}</div>
                  </td>
                  <td>
                    <strong>${escapeHtml(e.contact_name)}</strong>
                    <div class="form-hint">${escapeHtml(e.contact_phone)}</div>
                    ${e.contact_email ? `<div class="form-hint">${escapeHtml(e.contact_email)}</div>` : ""}
                  </td>
                  <td>${escapeHtml(e.message)}</td>
                  <td>
                    <select class="form-control" style="width:130px;" data-enq-status="${escapeHtml(e.id)}">
                      ${["new", "contacted", "scheduled", "closed"]
                        .map((s) => `<option value="${s}" ${e.status === s ? "selected" : ""}>${s}</option>`)
                        .join("")}
                    </select>
                  </td>
                  <td>
                    <button class="btn btn-primary btn-sm" data-enq-save="${escapeHtml(e.id)}">Update</button>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;

    el.querySelectorAll("[data-enq-save]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.enqSave;
        const status = el.querySelector(`[data-enq-status="${id}"]`).value;
        try {
          await api.patch(`/owners/enquiries/${id}`, { status });
          showToast("Enquiry status updated.", "success");
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  } catch (err) {
    el.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

async function loadDocuments() {
  const el = document.getElementById("owner-documents");
  try {
    const docs = await api.get("/owners/documents");
    if (!docs.length) {
      el.innerHTML = `<p class="muted">No verification documents uploaded yet.</p>`;
      return;
    }
    el.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Type</th><th>Status</th><th>Notes</th><th>Uploaded</th><th>View</th></tr>
          </thead>
          <tbody>
            ${docs
              .map(
                (d) => `
                <tr>
                  <td>${escapeHtml(d.document_type)}</td>
                  <td><span class="badge ${statusBadgeClass(d.status)}">${escapeHtml(d.status)}</span></td>
                  <td>${escapeHtml(d.notes || "—")}</td>
                  <td>${escapeHtml(formatDate(d.created_at))}</td>
                  <td><button class="btn btn-outline btn-sm" data-doc-url="${escapeHtml(d.id)}">Open Secure Link</button></td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;

    el.querySelectorAll("[data-doc-url]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          const data = await api.get(`/owners/documents/${btn.dataset.docUrl}/url`);
          window.open(data.signed_url, "_blank", "noopener,noreferrer");
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  } catch (err) {
    el.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

function wireDocUpload() {
  const form = document.getElementById("doc-upload-form");
  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    showInlineAlert("doc-alert", "");
    const btn = document.getElementById("doc-upload-btn");
    btn.disabled = true;
    const fd = new FormData(form);
    try {
      await api.upload("/owners/documents", fd);
      form.reset();
      showInlineAlert("doc-alert", "Verification document uploaded privately for admin review.", "success");
      await loadDocuments();
    } catch (err) {
      showInlineAlert("doc-alert", err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
}

(async function init() {
  const { appName } = await initLayout();
  document.title = `Owner Dashboard — ${appName}`;
  const profile = await requireAuth(["owner", "admin"]);
  if (!profile) return;

  const badge = profile.is_verified_owner
    ? `<span class="badge badge-success">Verified Owner</span>`
    : `<span class="badge badge-warning">Verification Pending</span>`;
  document.getElementById("owner-greeting").innerHTML = `${escapeHtml(profile.full_name)} ${badge}`;

  wireTabs();
  wireDocUpload();
  await Promise.all([loadProperties(), loadEnquiries(), loadDocuments()]);
})();
