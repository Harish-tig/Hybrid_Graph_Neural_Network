/* Try Model: fetch SAVED 2023 rankings from /api/run and display them.
 * Nothing here runs a model — the API returns rows from ranked_2023.csv. */
(function () {
  "use strict";
  const root = document.querySelector("[data-try-model]");
  if (!root) return;
  const MIN = Number(root.dataset.min);
  const MAX = Number(root.dataset.max);
  const MIN_LOADER_MS = 420; // keep the loader visible briefly so the change is perceivable
  const fmt = (v, d) => (v === null || v === undefined ? "—" : Number(v).toFixed(d).replace("-", "−"));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const titleCase = (s) => String(s || "").toLowerCase().replace(/(^|[\s(\-])([a-z])/g, (m, p, c) => p + c.toUpperCase());

  function validate(raw) {
    const s = String(raw).trim();
    if (!/^\d+$/.test(s)) return `Enter a whole number from ${MIN} to ${MAX}.`;
    const n = Number(s);
    if (n < MIN || n > MAX) return `Choose between ${MIN} and ${MAX} units.`;
    return null;
  }

  const LOADER = `
    <div class="loader" role="status" aria-live="polite">
      <svg class="loader__graph" viewBox="0 0 56 56" aria-hidden="true">
        <line x1="12" y1="14" x2="44" y2="14"/><line x1="44" y1="14" x2="44" y2="42"/>
        <line x1="44" y1="42" x2="12" y2="42"/><line x1="12" y1="42" x2="12" y2="14"/><line x1="12" y1="14" x2="44" y2="42"/>
        <circle cx="12" cy="14" r="5"/><circle cx="44" cy="14" r="5"/><circle cx="44" cy="42" r="5"/><circle cx="12" cy="42" r="5"/>
      </svg>
      <span>Loading saved predictions…</span>
    </div>`;

  function renderResults(out, data) {
    const modeText = data.mode === "worst" ? "Worst · lowest predicted" : "Best · highest predicted";
    const rows = data.rows
      .map((r) => {
        const diffCls = r.difference < 0 ? "neg" : "pos";
        const nosat = r.has_satellite === 0
          ? '<span class="flag flag--nosat" title="No satellite record for this unit">no sat</span>' : "";
        return `<tr>
          <td class="n" data-label="Rank">${r.rank}</td>
          <td data-label="State">${esc(titleCase(r.state))}</td>
          <td data-label="District">${esc(titleCase(r.district))}</td>
          <td data-label="Subdistrict" class="strong">${esc(titleCase(r.subdistrict))}${nosat}</td>
          <td class="n" data-label="Predicted">${fmt(r.predicted_score, 2)}</td>
          <td class="n" data-label="Actual">${fmt(r.actual_score, 2)}</td>
          <td class="n ${diffCls}" data-label="Difference">${r.difference > 0 ? "+" : ""}${fmt(r.difference, 2)}</td>
        </tr>`;
      })
      .join("");

    out.innerHTML = `
      <div class="results__label">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.01"/></svg>
        <span>${esc(data.label)}</span>
      </div>
      <div class="results__meta">
        <span class="chip chip--green"><span class="chip__dot"></span>${esc(data.model_name)}</span>
        <span class="chip">Prediction year ${data.year}</span>
        <span class="chip">${modeText}</span>
        <span class="chip">${data.n} of ${data.eligible_units.toLocaleString()} eligible units</span>
      </div>
      <div class="table-wrap">
        <table class="data-table table-stack">
          <caption>Saved out-of-fold predictions on the original PGI scale · source: ${esc(data.source)} · Difference = predicted − actual</caption>
          <thead><tr>
            <th scope="col" class="n">Rank</th><th scope="col">State</th><th scope="col">District</th>
            <th scope="col">Subdistrict</th><th scope="col" class="n">Predicted Score</th>
            <th scope="col" class="n">Actual Score</th><th scope="col" class="n">Difference</th>
          </tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <figure class="card chart-card mt-5">
        <h3>Predicted vs actual 2023 score</h3>
        <div class="chart" data-results-chart role="img" aria-label="Horizontal bar chart comparing predicted and actual 2023 PGI scores for the selected units"></div>
        <div class="chart-legend">
          <span><i style="background:var(--green-hi)"></i>Predicted score</span>
          <span><i style="background:#8FB89C"></i>Actual score</span>
        </div>
      </figure>`;

    const chartEl = out.querySelector("[data-results-chart]");
    window.PGICharts.render(chartEl, "paired", {
      rows: data.rows.map((r) => ({ label: `${r.rank}. ${titleCase(r.subdistrict)}`, a: r.predicted_score, b: r.actual_score })),
      legend: ["Predicted", "Actual"],
      digits: 1,
    });
  }

  root.querySelectorAll("[data-model-form]").forEach((form) => {
    const model = form.dataset.model;
    const input = form.querySelector('input[name="n"]');
    const wrap = form.querySelector(".input-number");
    const errEl = form.querySelector(".field__error");
    const btn = form.querySelector("button[type=submit]");
    const out = document.getElementById(`results-${model}`);

    function showError(msg) {
      errEl.textContent = msg || "";
      wrap.classList.toggle("is-invalid", Boolean(msg));
      input.setAttribute("aria-invalid", String(Boolean(msg)));
    }

    form.querySelectorAll("[data-step]").forEach((b) =>
      b.addEventListener("click", () => {
        const cur = /^\d+$/.test(input.value) ? Number(input.value) : Number(input.defaultValue);
        input.value = Math.min(MAX, Math.max(MIN, cur + Number(b.dataset.step)));
        showError(validate(input.value));
      })
    );
    input.addEventListener("input", () => showError(validate(input.value)));

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const err = validate(input.value);
      showError(err);
      if (err) {
        input.focus();
        return;
      }
      const mode = form.querySelector('input[name="mode"]:checked').value;
      const n = Number(input.value);
      btn.disabled = true;
      btn.classList.add("is-loading");
      out.setAttribute("aria-busy", "true");
      out.innerHTML = LOADER;
      const started = performance.now();
      try {
        const url = `${root.dataset.api}?model=${encodeURIComponent(model)}&n=${n}&mode=${encodeURIComponent(mode)}`;
        const res = await fetch(url, { headers: { Accept: "application/json" } });
        const data = await res.json().catch(() => ({}));
        const wait = MIN_LOADER_MS - (performance.now() - started);
        if (wait > 0) await new Promise((r) => setTimeout(r, wait));
        if (!res.ok) {
          const details = (data.details || [data.error || `Request failed (${res.status})`]).map(esc).join("<br>");
          out.innerHTML = `<div class="results__error" role="alert">${details}</div>`;
          return;
        }
        renderResults(out, data);
      } catch (ex) {
        out.innerHTML = '<div class="results__error" role="alert">Could not load the saved results. Check that the Flask server is running.</div>';
      } finally {
        btn.disabled = false;
        btn.classList.remove("is-loading");
        out.removeAttribute("aria-busy");
      }
    });
  });
})();
