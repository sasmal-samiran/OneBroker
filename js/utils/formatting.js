import { withBase } from "../config.js";

const CATEGORY_LABELS = {
  boys_pg: "Boys PG",
  girls_pg: "Girls PG",
  coliving_pg: "Co-living PG",
  shared_room: "Shared Room",
  single_room: "Single Room",
  flat: "Flat / Apartment",
};

const ROOM_TYPE_LABELS = {
  private: "Private Room",
  double_sharing: "Double Sharing",
  triple_sharing: "Triple Sharing",
  dormitory: "Dormitory",
  studio: "Studio",
  "1bhk": "1 BHK",
  "2bhk": "2 BHK",
  "3bhk": "3 BHK",
  other: "Other",
};

const GENDER_LABELS = {
  male: "Male",
  female: "Female",
  any: "Any Gender",
};

const FOOD_LABELS = {
  included: "Food Included",
  optional: "Food Optional",
  not_available: "No Food",
};

export function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function formatINR(amount) {
  const num = Number(amount ?? 0);
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number.isFinite(num) ? num : 0);
}

export function formatDate(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function categoryLabel(value) {
  return CATEGORY_LABELS[value] || value || "";
}

export function roomTypeLabel(value) {
  return ROOM_TYPE_LABELS[value] || value || "";
}

export function genderLabel(value) {
  return GENDER_LABELS[value] || value || "";
}

export function foodLabel(value) {
  return FOOD_LABELS[value] || value || "";
}

export function statusBadgeClass(status) {
  const map = {
    approved: "badge-success",
    verified: "badge-success",
    scheduled: "badge-success",
    pending: "badge-warning",
    new: "badge-info",
    contacted: "badge-primary",
    rejected: "badge-danger",
    archived: "badge",
    closed: "badge",
  };
  return map[status] || "badge";
}

export function buildPropertyUrl(slug) {
  return `${withBase("/pages/property-details.html")}?slug=${encodeURIComponent(slug)}`;
}
