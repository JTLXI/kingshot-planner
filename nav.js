// The ☰ Menu dropdown at the top left of every page: opens on click, closes on a click elsewhere or Escape.
for (const menu of document.querySelectorAll(".sitemenu")) {
  const btn = menu.querySelector(".sitemenu-btn");
  const set = open => { menu.classList.toggle("open", open); btn.setAttribute("aria-expanded", String(open)); };
  btn.addEventListener("click", e => { e.stopPropagation(); set(!menu.classList.contains("open")); });
  document.addEventListener("click", e => { if (!menu.contains(e.target)) set(false); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") set(false); });
}
