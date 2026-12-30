import { api } from "../api.js";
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
import { showToast } from "../utils/notifications.js";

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

async function loadStats() {
  const stats = await api.get("/admin/stats");
  document.getElementById("admin-stats").innerHTML = `
    <div class="card stat-card"><span>Pending Review</span><strong>${stats.pending_properties}</strong></div>
    <div class="card stat-card"><span>Approved Listings</span><strong>${stats.approved_properties}</strong></div>
    <div class="card stat-card"><span>Owners / Customers</span><strong>${stats.total_owners} / ${stats.total_customers}</strong></div>
    <div class="card stat-card"><span>New / Total Enquiries</span><strong>${stats.new_enquiries} / ${stats.total_enquiries}</strong></div>
  `;
}

async function loadProperties() {
  const statusFilter = document.getElementById("admin-prop-filter")?.value || "";
  const el = document.getElementById("admin-properties");
  const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}&page_size=50` : "?page_size=50";

  try {
    const data = await api.get(`/admin/properties${query}`);
    if (!data.items.length) {
      el.innerHTML = `<div class="empty-state"><h3>No listings in this view</h3><p>Submissions from owners will appear here for moderation.</p></div>`;
      return;
    }

    el.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr><th>Property</th><th>Rent</th><th>Status</th><th>Featured</th><th>Actions</th></tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (p) => `
                <tr>
                  <td>
                    <a href="${escapeHtml(buildPropertyUrl(p.slug))}"><strong>${escapeHtml(p.name)}</strong></a>
                    <div class="form-hint">${escapeHtml(categoryLabel(p.category))} · ${escapeHtml(p.locality)}, ${escapeHtml(p.city)}</div>
                  </td>
                  <td class="tabular">${escapeHtml(formatINR(p.monthly_rent))}</td>
                  <td><span class="badge ${statusBadgeClass(p.verification_status)}">${escapeHtml(p.verification_status)}</span></td>
                  <td>${p.is_featured ? "Yes" : "No"}</td>
                  <td>
                    <div class="actions-inline">
                      <button class="btn btn-success btn-sm" data-approve="${escapeHtml(p.id)}">Approve</button>
                      <button class="btn btn-outline btn-sm" data-feature="${escapeHtml(p.id)}" data-next-featured="${!p.is_featured}">${p.is_featured ? "Unfeature" : "Feature"}</button>
                      <button class="btn btn-danger btn-sm" data-reject="${escapeHtml(p.id)}">Reject</button>
                      <button class="btn btn-outline btn-sm" data-archive="${escapeHtml(p.id)}">Archive</button>
                    </div>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;

    el.querySelectorAll("[data-approve]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.patch(`/admin/properties/${btn.dataset.approve}/moderate`, { action: "approve" });
          showToast("Property approved.", "success");
          await Promise.all([loadStats(), loadProperties()]);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    el.querySelectorAll("[data-feature]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.patch(`/admin/properties/${btn.dataset.feature}/moderate`, {
            action: "approve",
            is_featured: btn.dataset.nextFeatured === "true",
          });
          showToast("Featured status updated.", "success");
          await Promise.all([loadStats(), loadProperties()]);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    el.querySelectorAll("[data-reject]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const reason = window.prompt("Enter rejection reason for the owner:");
        if (!reason?.trim()) return;
        try {
          await api.patch(`/admin/properties/${btn.dataset.reject}/moderate`, {
            action: "reject",
            rejection_reason: reason.trim(),
          });
          showToast("Property rejected.", "info");
          await Promise.all([loadStats(), loadProperties()]);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    el.querySelectorAll("[data-archive]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.patch(`/admin/properties/${btn.dataset.archive}/moderate`, { action: "archive" });
          showToast("Property archived.", "info");
          await Promise.all([loadStats(), loadProperties()]);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  } catch (err) {
    el.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

async function loadUsers() {
  const el = document.getElementById("admin-users");
  const users = await api.get("/admin/users?limit=100");
  el.innerHTML = `
    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr>
        </thead>
        <tbody>
          ${users
            .map(
              (u) => `
              <tr>
                <td><strong>${escapeHtml(u.full_name)}</strong><div class="form-hint">${escapeHtml(u.phone || "")}</div></td>
                <td>${escapeHtml(u.email)}</td>
                <td><span class="badge badge-primary">${escapeHtml(u.role)}</span></td>
                <td>
                  <span class="badge ${u.is_active ? "badge-success" : "badge-danger"}">${u.is_active ? "Active" : "Suspended"}</span>
                  ${u.role === "owner" ? `<span class="badge ${u.is_verified_owner ? "badge-success" : "badge-warning"}">${u.is_verified_owner ? "Verified" : "Unverified"}</span>` : ""}
                </td>
                <td>
                  <div class="actions-inline">
                    ${u.role === "owner" ? `<button class="btn btn-outline btn-sm" data-verify-owner="${escapeHtml(u.id)}" data-next-verify="${!u.is_verified_owner}">${u.is_verified_owner ? "Unverify" : "Verify Owner"}</button>` : ""}
                    ${u.role !== "admin" ? `<button class="btn ${u.is_active ? "btn-danger" : "btn-success"} btn-sm" data-toggle-active="${escapeHtml(u.id)}" data-next-active="${!u.is_active}">${u.is_active ? "Suspend" : "Activate"}</button>` : ""}
                  </div>
                </td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;

  el.querySelectorAll("[data-verify-owner]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.patch(`/admin/users/${btn.dataset.verifyOwner}`, {
          is_verified_owner: btn.dataset.nextVerify === "true",
        });
        showToast("Owner verification updated.", "success");
        await loadUsers();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  el.querySelectorAll("[data-toggle-active]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.patch(`/admin/users/${btn.dataset.toggleActive}`, {
          is_active: btn.dataset.nextActive === "true",
        });
        showToast("User status updated.", "success");
        await loadUsers();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

async function loadDocuments() {
  const el = document.getElementById("admin-documents");
  const docs = await api.get("/admin/documents");
  if (!docs.length) {
    el.innerHTML = `<div class="empty-state"><h3>No verification documents submitted</h3></div>`;
    return;
  }
  el.innerHTML = `
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Type</th><th>Status</th><th>Uploaded</th><th>Actions</th></tr></thead>
        <tbody>
          ${docs
            .map(
              (d) => `
              <tr>
                <td>${escapeHtml(d.document_type)}</td>
                <td><span class="badge ${statusBadgeClass(d.status)}">${escapeHtml(d.status)}</span></td>
                <td>${escapeHtml(formatDate(d.created_at))}</td>
                <td>
                  <div class="actions-inline">
                    <button class="btn btn-outline btn-sm" data-open-doc="${escapeHtml(d.id)}">View</button>
                    <button class="btn btn-success btn-sm" data-verify-doc="${escapeHtml(d.id)}">Verify &amp; Badge Owner</button>
                    <button class="btn btn-danger btn-sm" data-reject-doc="${escapeHtml(d.id)}">Reject</button>
                  </div>
                </td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;

  el.querySelectorAll("[data-open-doc]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const res = await api.get(`/admin/documents/${btn.dataset.openDoc}/url`);
        window.open(res.signed_url, "_blank", "noopener,noreferrer");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  el.querySelectorAll("[data-verify-doc]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.patch(`/admin/documents/${btn.dataset.verifyDoc}`, {
          status: "verified",
          mark_owner_verified: true,
        });
        showToast("Document & owner verified.", "success");
        await Promise.all([loadDocuments(), loadUsers()]);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  el.querySelectorAll("[data-reject-doc]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const notes = window.prompt("Optional note for the owner:") || "";
      try {
        await api.patch(`/admin/documents/${btn.dataset.rejectDoc}`, { status: "rejected", notes });
        showToast("Document rejected.", "info");
        await loadDocuments();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

async function loadEnquiries() {
  const el = document.getElementById("admin-enquiries");
  const items = await api.get("/admin/enquiries?limit=100");
  if (!items.length) {
    el.innerHTML = `<div class="empty-state"><h3>No enquiries yet</h3></div>`;
    return;
  }
  el.innerHTML = `
    <div class="table-wrap">
      <table class="data-table">
        <thead><tr><th>Property</th><th>Contact</th><th>Message</th><th>Status</th><th>Date</th></tr></thead>
        <tbody>
          ${items
            .map(
              (e) => `
              <tr>
                <td><a href="${escapeHtml(buildPropertyUrl(e.property_slug))}">${escapeHtml(e.property_name)}</a></td>
                <td>${escapeHtml(e.contact_name)}<div class="form-hint">${escapeHtml(e.contact_phone)}</div></td>
                <td>${escapeHtml(e.message)}</td>
                <td><span class="badge ${statusBadgeClass(e.status)}">${escapeHtml(e.status)}</span></td>
                <td>${escapeHtml(formatDate(e.created_at))}</td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
}

(async function init() {
  const { appName } = await initLayout();
  document.title = `Admin Dashboard — ${appName}`;
  const profile = await requireAuth(["admin"]);
  if (!profile) return;

  wireTabs();
  document.getElementById("admin-prop-filter")?.addEventListener("change", loadProperties);
  await Promise.all([loadStats(), loadProperties(), loadUsers(), loadDocuments(), loadEnquiries()]);
})();
