/* utils.js — shared helpers for SoftBot frontend */

/**
 * Mark the active nav link based on current page filename.
 */
function setActiveNav() {
  const current = location.pathname.split("/").pop();
  document.querySelectorAll(".nav-links a").forEach(a => {
    const href = a.getAttribute("href").split("/").pop();
    a.classList.toggle("active", href === current);
  });
}

/**
 * Show an alert banner.
 * @param {string} id   - element id
 * @param {string} msg  - message text
 * @param {"success"|"error"} type
 */
function showAlert(id, msg, type = "success") {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg;
  el.className = `alert alert-${type} show`;
  setTimeout(() => { el.className = `alert alert-${type}`; }, 4500);
}

/**
 * Format an ISO date string into a readable local time.
 */
function formatDate(iso) {
  return new Date(iso).toLocaleString(undefined, {
    year: "numeric", month: "short", day: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

document.addEventListener("DOMContentLoaded", setActiveNav);