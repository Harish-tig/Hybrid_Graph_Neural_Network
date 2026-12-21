/* Model Comparison: interactive metric explorer backed by /api/comparison.
 * All numbers come from the V4 result files served by the API. */
(function () {
  "use strict";
  const root = document.querySelector("[data-metric-explorer]");
  if (!root) return;

  const METRICS = {
    rmse_z: { label: "RMSE (z)", better: "lower", digits: 4, note: "Root-mean-square error on per-year z-scores, eligible rows, out-of-fold." },
    mae_z: { label: "MAE (z)", better: "lower", digits: 4, note: "Mean absolute error on per-year z-scores." },
    r2_z: { label: "R² (z)", better: "higher", digits: 4, note: "Share of variance in z-scores explained by the predictions." },
    spearman_z: { label: "Spearman ρ", better: "higher", digits: 4, note: "Rank correlation between predicted and observed scores — how well the ordering is preserved." },
    rmse_orig: { label: "RMSE (PGI points)", better: "lower", digits: 2, note: "RMSE after converting each year back to the original PGI scale." },
    p_at_100_2023: { label: "Precision@100 (2023)", better: "higher", digits: 2, note: "Share of the predicted bottom-100 2023 eligible units that are in the observed bottom 100." },
    dist_p_at_20_2023: { label: "District P@20 (2023)", better: "higher", digits: 2, note: "Share of the predicted bottom-20 districts (school-weighted means over all 763 districts in 2023) in the observed bottom 20." },
    conformal_coverage: { label: "90% interval coverage", better: "target", digits: 4, note: "Empirical coverage of split-conformal 90% prediction intervals (target ≈ 0.90)." },
  };

  const buttons = root.querySelector("[data-metric-buttons]");
  const chart = root.querySelector("[data-metric-chart]");
  const noteEl = root.querySelector("[data-metric-note]");
  let overall = [];
  try {
    overall = JSON.parse(root.dataset.fallback || "[]");
  } catch (e) {
    overall = [];
  }

  function draw(key) {
    const m = METRICS[key];
    const vals = overall.map((r) => r[key]).filter((v) => v !== null && v !== undefined);
    let best;
    if (m.better === "lower") best = Math.min(...vals);
    else if (m.better === "higher") best = Math.max(...vals);
    else best = vals.reduce((a, v) => (Math.abs(v - 0.9) < Math.abs(a - 0.9) ? v : a), vals[0]);
    const hi = Math.max(...vals);
    // Bars always start at zero so small differences are not visually exaggerated.
    window.PGICharts.render(chart, "hbar", {
      rows: overall.map((r) => ({ label: r.model, value: r[key], hi: r[key] === best })),
      digits: m.digits,
      axisDigits: m.digits > 2 ? 2 : m.digits,
      min: 0,
      max: hi * 1.08,
      rowHeight: 34,
    });
    const dir = m.better === "target" ? "closest to 0.90 highlighted" : `${m.better} is better · best highlighted`;
    noteEl.textContent = `${m.note} (${dir}). Point estimates only — see the confidence intervals and paired tests below before comparing models.`;
    buttons.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.metric === key)));
  }

  Object.entries(METRICS).forEach(([key, m], i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "tab";
    b.dataset.metric = key;
    b.textContent = m.label;
    b.setAttribute("aria-pressed", i === 0 ? "true" : "false");
    b.addEventListener("click", () => draw(key));
    buttons.appendChild(b);
  });
  buttons.addEventListener("keydown", (e) => {
    const list = Array.from(buttons.querySelectorAll("button"));
    const i = list.indexOf(document.activeElement);
    if (i < 0) return;
    if (e.key === "ArrowRight") list[(i + 1) % list.length].focus();
    if (e.key === "ArrowLeft") list[(i - 1 + list.length) % list.length].focus();
  });

  // Draw from embedded data immediately, then refresh from the API (same source files).
  if (overall.length) draw("rmse_z");
  fetch(root.dataset.api, { headers: { Accept: "application/json" } })
    .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
    .then((data) => {
      if (Array.isArray(data.overall) && data.overall.length) {
        overall = data.overall;
        const active = buttons.querySelector('[aria-pressed="true"]');
        draw(active ? active.dataset.metric : "rmse_z");
      }
    })
    .catch(() => {
      if (!overall.length) chart.innerHTML = '<p class="muted">Comparison data could not be loaded.</p>';
    });
})();
