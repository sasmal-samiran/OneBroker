import { api } from "../api.js";
import { withBase } from "../config.js";
import { initLayout } from "../common.js";
import {
  categoryLabel,
  escapeHtml,
  foodLabel,
  formatINR,
  genderLabel,
  roomTypeLabel,
} from "../utils/formatting.js";
import { showInlineAlert, showToast } from "../utils/notifications.js";
import { setCanonical, setMeta, setStructuredData } from "../utils/seo.js";

function renderGallery(images, name) {
  if (!images?.length) {
    return `<div class="gallery-main"><span>No photos uploaded yet</span></div>`;
  }
  const initial = images.find((i) => i.is_primary) || images[0];
  const thumbs = images
    .map(
      (img) => `
      <button type="button" class="gallery-thumb ${img.id === initial.id ? "active" : ""}" data-src="${escapeHtml(img.url)}" data-alt="${escapeHtml(img.alt_text || name)}">
        <img src="${escapeHtml(img.url)}" alt="${escapeHtml(img.alt_text || name)}" loading="lazy" />
      </button>`
    )
    .join("");

  return `
    <div class="gallery-main">
      <img id="gallery-active-img" src="${escapeHtml(initial.url)}" alt="${escapeHtml(initial.alt_text || name)}" />
    </div>
    ${images.length > 1 ? `<div class="gallery-thumbs">${thumbs}</div>` : ""}
  `;
}

function wireGallerySwitcher() {
  const active = document.getElementById("gallery-active-img");
  if (!active) return;
  document.querySelectorAll(".gallery-thumb").forEach((btn) => {
    btn.addEventListener("click", () => {
      active.src = btn.dataset.src;
      active.alt = btn.dataset.alt || "";
      document.querySelectorAll(".gallery-thumb").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
  });
}

(async function init() {
  const { profile, appName } = await initLayout();
  const container = document.getElementById("property-detail-root");
  const slug = new URLSearchParams(window.location.search).get("slug");

  if (!slug) {
    container.innerHTML = `<div class="empty-state"><h2>Property not specified</h2><a href="${withBase("/pages/search.html")}" class="btn btn-primary">Browse Listings</a></div>`;
    return;
  }

  try {
    const prop = await api.get(`/properties/${encodeURIComponent(slug)}`, Boolean(profile));
    const pageTitle = `${prop.name} in ${prop.locality}, ${prop.city} — ${appName}`;
    const pageDesc = prop.description
      ? prop.description.slice(0, 155)
      : `${categoryLabel(prop.category)} in ${prop.locality}, ${prop.city} starting at ${formatINR(prop.monthly_rent)}/month on ${appName}.`;
    document.title = pageTitle;
    setMeta("name", "description", pageDesc);
    setMeta("property", "og:title", pageTitle);
    setMeta("property", "og:description", pageDesc);
    setMeta("property", "og:type", "website");
    setCanonical(window.location.href.split("#")[0]);
    if (prop.images?.length) {
      setMeta("property", "og:image", prop.images[0].url);
    }
    if (prop.verification_status === "approved") {
      setStructuredData("ld-property", {
        "@context": "https://schema.org",
        "@type": "Residence",
        name: prop.name,
        description: pageDesc,
        url: window.location.href.split("#")[0],
        image: prop.images?.map((i) => i.url) || [],
        address: {
          "@type": "PostalAddress",
          streetAddress: prop.address,
          addressLocality: prop.locality,
          addressRegion: prop.state,
          postalCode: prop.pincode || undefined,
          addressCountry: "IN",
        },
        offers: {
          "@type": "Offer",
          price: String(prop.monthly_rent),
          priceCurrency: "INR",
          availability: prop.is_available
            ? "https://schema.org/InStock"
            : "https://schema.org/OutOfStock",
        },
      });
    }

    const amenitiesHtml = prop.amenities?.length
      ? `<div class="amenity-pills">${prop.amenities.map((a) => `<span class="badge badge-primary">${escapeHtml(a.name)}</span>`).join("")}</div>`
      : `<p class="muted">No specific amenities listed.</p>`;

    container.innerHTML = `
      <div class="detail-layout">
        <div>
          ${renderGallery(prop.images, prop.name)}
          <div style="display:flex;gap:0.45rem;flex-wrap:wrap;margin-bottom:0.65rem;">
            <span class="badge badge-primary">${escapeHtml(categoryLabel(prop.category))}</span>
            ${prop.owner_verified ? `<span class="badge badge-success">Verified Owner</span>` : ""}
            ${prop.verification_status !== "approved" ? `<span class="badge badge-warning">Status: ${escapeHtml(prop.verification_status)}</span>` : ""}
          </div>
          <h1 style="font-size:clamp(1.6rem,3vw,2.2rem);margin-bottom:0.25rem;">${escapeHtml(prop.name)}</h1>
          <p>${escapeHtml(prop.address)}, ${escapeHtml(prop.locality)}, ${escapeHtml(prop.city)}, ${escapeHtml(prop.state)} ${prop.pincode ? escapeHtml(prop.pincode) : ""}</p>
          ${prop.landmark ? `<p class="form-hint">Landmark: ${escapeHtml(prop.landmark)}</p>` : ""}

          <div class="specs-grid">
            <div class="spec-box"><span>Monthly Rent</span><strong class="tabular">${escapeHtml(formatINR(prop.monthly_rent))}</strong></div>
            <div class="spec-box"><span>Security Deposit</span><strong class="tabular">${escapeHtml(formatINR(prop.security_deposit))}</strong></div>
            <div class="spec-box"><span>Room Type</span><strong>${escapeHtml(roomTypeLabel(prop.room_type))}</strong></div>
            <div class="spec-box"><span>Gender</span><strong>${escapeHtml(genderLabel(prop.gender_preference))}</strong></div>
            <div class="spec-box"><span>Food</span><strong>${escapeHtml(foodLabel(prop.food_availability))}</strong></div>
            <div class="spec-box"><span>Available Beds</span><strong>${escapeHtml(prop.available_beds)}</strong></div>
          </div>

          <section class="card card-body" style="margin-bottom:1.25rem;">
            <h3>About this property</h3>
            <p style="white-space:pre-line;margin:0;">${escapeHtml(prop.description || "No additional description provided by the owner.")}</p>
          </section>

          <section class="card card-body" style="margin-bottom:1.25rem;">
            <h3>Amenities</h3>
            ${amenitiesHtml}
          </section>

          <section class="card card-body">
            <h3>House Rules &amp; Notes</h3>
            <p style="white-space:pre-line;margin:0;">${escapeHtml(prop.rules || "No special rules specified.")}</p>
          </section>
        </div>

        <aside class="detail-sidebar">
          <div class="card card-body">
            <div class="property-price tabular" style="font-size:1.75rem;">
              ${escapeHtml(formatINR(prop.monthly_rent))} <span>/ month</span>
            </div>
            <p class="form-hint" style="margin-bottom:1rem;">Listed by <strong>${escapeHtml(prop.owner_name || "Property Owner")}</strong></p>

            <button type="button" class="btn btn-outline btn-block" id="fav-btn" style="margin-bottom:1.25rem;">
              Save to Favourites
            </button>

            <h3>Send an Enquiry</h3>
            <div id="enquiry-alert"></div>
            <form id="enquiry-form">
              <div class="form-group">
                <label class="form-label" for="enq-name">Your Name</label>
                <input class="form-control" id="enq-name" name="contact_name" value="${escapeHtml(profile?.full_name || "")}" required />
              </div>
              <div class="form-group">
                <label class="form-label" for="enq-phone">Phone Number</label>
                <input class="form-control" id="enq-phone" name="contact_phone" value="${escapeHtml(profile?.phone || "")}" placeholder="10-digit mobile number" required />
              </div>
              <div class="form-group">
                <label class="form-label" for="enq-message">Message</label>
                <textarea class="form-control" id="enq-message" name="message" placeholder="Ask about room availability, move-in date, or schedule a visit..." minlength="10" required></textarea>
              </div>
              <button type="submit" class="btn btn-primary btn-block" id="enquiry-submit-btn">
                ${profile ? "Send Enquiry" : "Log In to Enquire"}
              </button>
            </form>
          </div>
        </aside>
      </div>
    `;

    wireGallerySwitcher();

    document.getElementById("fav-btn")?.addEventListener("click", async () => {
      if (!profile) {
        window.location.href = `${withBase("/pages/login.html")}?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
        return;
      }
      try {
        await api.post(`/favourites/${prop.id}`);
        showToast("Saved to your favourites.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("enquiry-form")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!profile) {
        window.location.href = `${withBase("/pages/login.html")}?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
        return;
      }
      const btn = document.getElementById("enquiry-submit-btn");
      btn.disabled = true;
      showInlineAlert("enquiry-alert", "");
      const fd = new FormData(event.target);
      try {
        await api.post("/enquiries", {
          property_id: prop.id,
          contact_name: String(fd.get("contact_name")).trim(),
          contact_phone: String(fd.get("contact_phone")).trim(),
          message: String(fd.get("message")).trim(),
        });
        event.target.reset();
        showInlineAlert("enquiry-alert", "Enquiry sent! The owner can now contact you.", "success");
        showToast("Enquiry submitted successfully.", "success");
      } catch (err) {
        showInlineAlert("enquiry-alert", err.message, "error");
      } finally {
        btn.disabled = false;
      }
    });
  } catch (err) {
    container.innerHTML = `
      <div class="empty-state" style="margin:2.5rem 0;">
        <h2>Listing not found</h2>
        <p>${escapeHtml(err.message)}</p>
        <a href="${withBase("/pages/search.html")}" class="btn btn-primary">Back to Search</a>
      </div>`;
  }
})();
