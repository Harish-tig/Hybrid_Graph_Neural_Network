/* Hamburger drawer: open/close, focus trap, Escape to close, inert when hidden. */
(function () {
  "use strict";
  const body = document.body;
  const drawer = document.getElementById("site-drawer");
  const toggle = document.querySelector("[data-menu-toggle]");
  if (!drawer || !toggle) return;

  const focusables = () =>
    Array.from(drawer.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'));
  let lastFocus = null;

  function setOpen(open) {
    body.classList.toggle("menu-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    drawer.setAttribute("aria-hidden", String(!open));
    if (open) {
      drawer.removeAttribute("inert");
      lastFocus = document.activeElement;
      const active = drawer.querySelector(".drawer__item.is-active") || focusables()[0];
      window.setTimeout(() => active && active.focus(), 60);
    } else {
      drawer.setAttribute("inert", "");
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    }
  }

  drawer.setAttribute("inert", "");
  toggle.addEventListener("click", () => setOpen(!body.classList.contains("menu-open")));
  document.querySelectorAll("[data-menu-close]").forEach((el) =>
    el.addEventListener("click", () => setOpen(false))
  );

  document.addEventListener("keydown", (e) => {
    if (!body.classList.contains("menu-open")) return;
    if (e.key === "Escape") {
      e.preventDefault();
      setOpen(false);
      return;
    }
    if (e.key === "Tab") {
      const items = focusables();
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  });
})();
