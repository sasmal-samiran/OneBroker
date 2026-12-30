import {
  buildPropertyUrl,
  categoryLabel,
  escapeHtml,
  foodLabel,
  formatINR,
  genderLabel,
  roomTypeLabel,
} from "../utils/formatting.js";

export function renderPropertyCard(prop) {
  const url = buildPropertyUrl(prop.slug);
  const thumbHtml = prop.primary_image_url
    ? `<img src="${escapeHtml(prop.primary_image_url)}" alt="${escapeHtml(prop.name)}" loading="lazy" />`
    : `<span>No photos uploaded yet</span>`;

  const bedsLabel =
    prop.available_beds > 0
      ? `${prop.available_beds} bed${prop.available_beds === 1 ? "" : "s"} available`
      : "Currently full";

  return `
    <article class="property-card">
      <a href="${escapeHtml(url)}" class="property-thumb" aria-label="${escapeHtml(prop.name)}">
        ${thumbHtml}
        <span class="badge badge-primary badge-overlay">${escapeHtml(categoryLabel(prop.category))}</span>
      </a>
      <div class="property-card-body">
        <div class="property-price tabular">
          ${escapeHtml(formatINR(prop.monthly_rent))} <span>/ month</span>
        </div>
        <a href="${escapeHtml(url)}" class="property-title">${escapeHtml(prop.name)}</a>
        <div class="property-location">
          ${escapeHtml(prop.locality)}, ${escapeHtml(prop.city)}
          ${prop.landmark ? ` · Near ${escapeHtml(prop.landmark)}` : ""}
        </div>
        <div class="property-meta">
          <span class="badge">${escapeHtml(roomTypeLabel(prop.room_type))}</span>
          <span class="badge">${escapeHtml(genderLabel(prop.gender_preference))}</span>
          <span class="badge">${escapeHtml(foodLabel(prop.food_availability))}</span>
        </div>
        <div class="property-card-footer">
          <a href="${escapeHtml(url)}" class="btn btn-primary btn-sm btn-block">View Details · ${escapeHtml(bedsLabel)}</a>
        </div>
      </div>
    </article>
  `;
}
