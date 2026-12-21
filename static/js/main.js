/* Shared page behaviour: scroll reveal, SVG animation control, tabs, lightbox. */
(function () {
  "use strict";
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const hasIO = "IntersectionObserver" in window;

  /* Scroll reveal ------------------------------------------------------ */
  const reveals = document.querySelectorAll(".reveal");
  if (!hasIO || reduced) {
    reveals.forEach((n) => n.classList.add("is-visible"));
  } else {
    const io = new IntersectionObserver(
      (entries) => entries.forEach((e) => {
        if (e.isIntersecting) {
          e.target.classList.add("is-visible");
          io.unobserve(e.target);
        }
      }),
      { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
    );
    reveals.forEach((n) => io.observe(n));
  }

  /* Inline SVG animation: play only while visible; never with reduced motion. */
  const svgs = document.querySelectorAll("svg.inline-svg");
  function setPlaying(svg, on) {
    if (on) svg.classList.add("is-playing");
    if (typeof svg.pauseAnimations === "function") {
      on ? svg.unpauseAnimations() : svg.pauseAnimations();
    }
  }
  if (reduced) {
    svgs.forEach((s) => typeof s.pauseAnimations === "function" && s.pauseAnimations());
  } else if (!hasIO) {
    svgs.forEach((s) => setPlaying(s, true));
  } else {
    const svgIO = new IntersectionObserver(
      (entries) => entries.forEach((e) => setPlaying(e.target, e.isIntersecting)),
      { threshold: 0.15 }
    );
    svgs.forEach((s) => {
      if (typeof s.pauseAnimations === "function") s.pauseAnimations();
      svgIO.observe(s);
    });
    document.addEventListener("visibilitychange", () => {
      svgs.forEach((s) => typeof s.pauseAnimations === "function" && (document.hidden ? s.pauseAnimations() : s.classList.contains("is-playing") && s.unpauseAnimations()));
    });
  }

  /* Tabs (WAI-ARIA pattern with arrow keys) ---------------------------- */
  document.querySelectorAll('[role="tablist"]').forEach((list) => {
    const tabs = Array.from(list.querySelectorAll('[role="tab"]'));
    function select(tab, focus) {
      tabs.forEach((t) => {
        const on = t === tab;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        const panel = document.getElementById(t.getAttribute("aria-controls"));
        if (panel) panel.hidden = !on;
      });
      if (focus) tab.focus();
      const panel = document.getElementById(tab.getAttribute("aria-controls"));
      if (panel) {
        panel.querySelectorAll(".reveal").forEach((n) => n.classList.add("is-visible"));
        panel.querySelectorAll("svg.inline-svg").forEach((s) => setPlaying(s, !reduced));
        if (window.PGICharts) window.PGICharts.renderAll(panel);
      }
      if (list.dataset.hash !== undefined && history.replaceState) {
        history.replaceState(null, "", "#" + tab.id.replace(/^tab-/, ""));
      }
    }
    tabs.forEach((t, i) => {
      t.addEventListener("click", () => select(t, false));
      t.addEventListener("keydown", (e) => {
        let j = null;
        if (e.key === "ArrowRight" || e.key === "ArrowDown") j = (i + 1) % tabs.length;
        if (e.key === "ArrowLeft" || e.key === "ArrowUp") j = (i - 1 + tabs.length) % tabs.length;
        if (e.key === "Home") j = 0;
        if (e.key === "End") j = tabs.length - 1;
        if (j !== null) {
          e.preventDefault();
          select(tabs[j], true);
        }
      });
    });
    const fromHash = location.hash && document.getElementById("tab-" + location.hash.slice(1));
    if (fromHash && tabs.includes(fromHash)) select(fromHash, false);
  });

  /* Lightbox for result figures --------------------------------------- */
  const lb = document.querySelector("[data-lightbox]");
  if (lb) {
    const img = lb.querySelector("img");
    let opener = null;
    const close = () => {
      lb.classList.remove("is-open");
      document.body.style.overflow = "";
      if (opener) opener.focus();
    };
    document.querySelectorAll("[data-zoom]").forEach((plate) => {
      plate.tabIndex = 0;
      plate.setAttribute("role", "button");
      plate.setAttribute("aria-label", "Enlarge figure");
      const open = () => {
        const src = plate.querySelector("img");
        if (!src) return;
        opener = plate;
        img.src = src.currentSrc || src.src;
        img.alt = src.alt;
        lb.classList.add("is-open");
        document.body.style.overflow = "hidden";
        lb.querySelector("[data-lightbox-close]").focus();
      };
      plate.addEventListener("click", open);
      plate.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          open();
        }
      });
    });
    lb.addEventListener("click", (e) => {
      if (e.target === lb || e.target.hasAttribute("data-lightbox-close")) close();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && lb.classList.contains("is-open")) close();
    });
  }
})();
