/* Lightweight SVG charts (no dependencies). Colours come from CSS classes.
 *
 *   PGICharts.render(el, kind, config)
 *   kinds: "hbar"   { rows:[{label,value,hi?,muted?}], digits, min?, max?, unit? }
 *          "paired" { rows:[{label,a,b}], legend:[aLabel,bLabel], digits, min? }
 *          "forest" { rows:[{label,mean,lo,hi,hi_light?}], digits, ref?, refLabel?, zero? }
 *
 * Elements with [data-chart] are rendered automatically and re-rendered on resize.
 */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function el(tag, attrs, text) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs || {}) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  }
  const fmt = (v, d) => (v === null || v === undefined || isNaN(v) ? "—" : Number(v).toFixed(d).replace("-", "−"));

  function niceTicks(lo, hi, n) {
    const span = hi - lo || 1;
    const step0 = span / n;
    const mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n) || 10 * mag;
    const out = [];
    for (let t = Math.ceil(lo / step) * step; t <= hi + 1e-9; t += step) out.push(+t.toFixed(10));
    return out;
  }

  function labelWidth(rows, width) {
    const longest = rows.reduce((m, r) => Math.max(m, String(r.label).length), 0);
    return Math.min(Math.max(longest * 6.6 + 12, 70), Math.max(width * 0.42, 90));
  }

  function truncate(s, max) {
    s = String(s);
    return s.length > max ? s.slice(0, max - 1) + "…" : s;
  }

  function frame(container, height) {
    const width = Math.max(container.clientWidth || 600, 260);
    const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", height: height, role: "presentation" });
    container.innerHTML = "";
    container.appendChild(svg);
    if (!reduced) container.classList.add("chart-anim");
    return { svg, width };
  }

  function axis(svg, x, y0, y1, lo, hi, digits, nTicks) {
    const g = el("g", { class: "grid" });
    const ticks = niceTicks(lo, hi, nTicks || 5);
    ticks.forEach((t) => {
      const xx = x(t);
      g.appendChild(el("line", { x1: xx, x2: xx, y1: y0, y2: y1 }));
      const tick = el("g", { class: "tick" });
      tick.appendChild(el("text", { x: xx, y: y1 + 16, "text-anchor": "middle" }, fmt(t, digits)));
      svg.appendChild(tick);
    });
    svg.insertBefore(g, svg.firstChild);
  }

  /* ---------------------------------------------------------------- hbar */
  function hbar(container, cfg) {
    const rows = cfg.rows || [];
    const rowH = cfg.rowHeight || 26;
    const top = 6;
    const height = top + rows.length * rowH + 28;
    const { svg, width } = frame(container, height);
    const lw = labelWidth(rows, width);
    const valW = 58;
    const vals = rows.map((r) => r.value).filter((v) => v !== null);
    const lo = cfg.min !== undefined ? cfg.min : Math.min(0, ...vals);
    const hi = cfg.max !== undefined ? cfg.max : Math.max(...vals) * 1.05;
    const x = (v) => lw + ((v - lo) / (hi - lo || 1)) * (width - lw - valW);
    axis(svg, x, top, top + rows.length * rowH, lo, hi, cfg.axisDigits ?? cfg.digits ?? 2, cfg.ticks);
    rows.forEach((r, i) => {
      const y = top + i * rowH;
      svg.appendChild(el("text", { class: "lbl lbl--strong", x: lw - 8, y: y + rowH / 2 + 4, "text-anchor": "end" }, truncate(r.label, 34)));
      if (r.value === null || r.value === undefined) return;
      const cls = r.hi ? "bar bar--hi" : r.muted ? "bar bar--muted" : "bar";
      const b = el("rect", { class: cls, x: x(lo), y: y + 5, width: Math.max(x(r.value) - x(lo), 1), height: rowH - 10, rx: 3 });
      b.style.animationDelay = `${i * 40}ms`;
      svg.appendChild(b);
      svg.appendChild(el("text", { class: "val", x: x(r.value) + 6, y: y + rowH / 2 + 4 }, fmt(r.value, cfg.digits ?? 3) + (cfg.unit || "")));
    });
  }

  /* -------------------------------------------------------------- paired */
  function paired(container, cfg) {
    const rows = cfg.rows || [];
    const rowH = 34;
    const top = 6;
    const height = top + rows.length * rowH + 28;
    const { svg, width } = frame(container, height);
    const lw = labelWidth(rows, width);
    const all = rows.flatMap((r) => [r.a, r.b]).filter((v) => v !== null);
    const lo = cfg.min !== undefined ? cfg.min : Math.floor((Math.min(...all) - 10) / 10) * 10;
    const hi = Math.ceil((Math.max(...all) + 5) / 10) * 10;
    const valW = 50;
    const x = (v) => lw + ((v - lo) / (hi - lo || 1)) * (width - lw - valW);
    axis(svg, x, top, top + rows.length * rowH, lo, hi, 0, 5);
    rows.forEach((r, i) => {
      const y = top + i * rowH;
      svg.appendChild(el("text", { class: "lbl lbl--strong", x: lw - 8, y: y + rowH / 2 + 4, "text-anchor": "end" }, truncate(r.label, 30)));
      const a = el("rect", { class: "bar bar--hi", x: x(lo), y: y + 5, width: Math.max(x(r.a) - x(lo), 1), height: 11, rx: 2 });
      const b = el("rect", { class: "bar bar--alt", x: x(lo), y: y + 18, width: Math.max(x(r.b) - x(lo), 1), height: 11, rx: 2 });
      a.style.animationDelay = b.style.animationDelay = `${i * 35}ms`;
      const ta = el("title", {}, `${cfg.legend[0]}: ${fmt(r.a, cfg.digits ?? 1)}`);
      a.appendChild(ta);
      b.appendChild(el("title", {}, `${cfg.legend[1]}: ${fmt(r.b, cfg.digits ?? 1)}`));
      svg.appendChild(a);
      svg.appendChild(b);
      svg.appendChild(el("text", { class: "val", x: x(r.a) + 5, y: y + 14 }, fmt(r.a, cfg.digits ?? 1)));
      svg.appendChild(el("text", { class: "val", x: x(r.b) + 5, y: y + 27 }, fmt(r.b, cfg.digits ?? 1)));
    });
  }

  /* -------------------------------------------------------------- forest */
  function forest(container, cfg) {
    const rows = cfg.rows || [];
    const rowH = 34;
    const top = 8;
    const height = top + rows.length * rowH + 30;
    const { svg, width } = frame(container, height);
    const lw = labelWidth(rows, width);
    const vals = rows.flatMap((r) => [r.lo, r.hi, r.mean]).concat(cfg.zero ? [0] : []).concat(cfg.ref !== undefined ? [cfg.ref] : []);
    let lo = Math.min(...vals);
    let hi = Math.max(...vals);
    const pad = (hi - lo) * 0.08 || 0.01;
    lo -= pad;
    hi += pad;
    const valW = 120;
    const x = (v) => lw + ((v - lo) / (hi - lo)) * (width - lw - valW);
    axis(svg, x, top, top + rows.length * rowH, lo, hi, cfg.axisDigits ?? cfg.digits ?? 3, 5);
    const refV = cfg.zero ? 0 : cfg.ref;
    if (refV !== undefined) {
      svg.appendChild(el("line", { class: "zero", x1: x(refV), x2: x(refV), y1: top - 4, y2: top + rows.length * rowH }));
      if (cfg.refLabel) svg.appendChild(el("text", { class: "lbl", x: x(refV) + 4, y: top + rows.length * rowH + 28, "text-anchor": "start" }, cfg.refLabel));
    }
    rows.forEach((r, i) => {
      const y = top + i * rowH + rowH / 2;
      svg.appendChild(el("text", { class: "lbl lbl--strong", x: lw - 10, y: y + 4, "text-anchor": "end" }, truncate(r.label, 34)));
      svg.appendChild(el("line", { class: "ci-line", x1: x(r.lo), x2: x(r.hi), y1: y, y2: y }));
      [r.lo, r.hi].forEach((v) => svg.appendChild(el("line", { class: "ci-line", x1: x(v), x2: x(v), y1: y - 5, y2: y + 5 })));
      const dot = el("circle", { class: r.hi_light ? "ci-dot" : "ci-dot ci-dot--muted", cx: x(r.mean), cy: y, r: 5.5 });
      dot.appendChild(el("title", {}, `${r.label}: ${fmt(r.mean, cfg.digits ?? 4)} [${fmt(r.lo, cfg.digits ?? 4)}, ${fmt(r.hi, cfg.digits ?? 4)}]`));
      svg.appendChild(dot);
      svg.appendChild(el("text", { class: "val", x: width - valW + 12, y: y + 4 },
        `${fmt(r.mean, cfg.digits ?? 4)} [${fmt(r.lo, cfg.digits ?? 4)}, ${fmt(r.hi, cfg.digits ?? 4)}]`));
    });
  }

  const KINDS = { hbar, paired, forest };

  function render(container, kind, cfg) {
    const fn = KINDS[kind];
    if (!fn || !container) return;
    try {
      fn(container, cfg);
      container.__chart = { kind, cfg };
    } catch (err) {
      container.innerHTML = '<p class="muted">Chart could not be drawn. See the data table below.</p>';
      if (window.console) console.error(err);
    }
  }

  function renderAll(root) {
    (root || document).querySelectorAll("[data-chart]").forEach((node) => {
      let cfg = {};
      try {
        cfg = JSON.parse(node.getAttribute("data-config") || "{}");
      } catch (e) {
        cfg = {};
      }
      render(node, node.getAttribute("data-chart"), cfg);
    });
  }

  let resizeTimer = null;
  let lastWidth = window.innerWidth;
  window.addEventListener("resize", () => {
    if (Math.abs(window.innerWidth - lastWidth) < 40) return;
    lastWidth = window.innerWidth;
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => {
      document.querySelectorAll(".chart").forEach((n) => {
        if (n.__chart) {
          n.classList.remove("chart-anim");
          KINDS[n.__chart.kind](n, n.__chart.cfg);
          n.classList.remove("chart-anim");
        }
      });
    }, 180);
  });

  window.PGICharts = { render, renderAll, fmt };
  document.addEventListener("DOMContentLoaded", () => renderAll());
})();
