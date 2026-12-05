// Shared site behaviour: mobile nav toggle and footer year.
document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.querySelector(".site-nav");

  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Case Studies dropdown: click/tap opens it (hover and keyboard focus are handled in CSS).
  document.querySelectorAll(".has-dropdown").forEach((item) => {
    const button = item.querySelector(".dropdown-toggle");
    if (!button) return;
    button.addEventListener("click", () => {
      const open = item.classList.toggle("open");
      button.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("click", (event) => {
      if (!item.contains(event.target)) {
        item.classList.remove("open");
        button.setAttribute("aria-expanded", "false");
      }
    });
  });

  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();
});


