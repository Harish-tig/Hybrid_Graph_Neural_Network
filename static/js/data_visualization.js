/* Data page: feature-group explorer and relation explorer.
 * Group counts, sources and example features come from feature_manifest.csv
 * (served by /api/graph); explanatory text comes from web_data/data.json. */
(function () {
  "use strict";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* Feature-group explorer -------------------------------------------- */
  const fx = document.querySelector("[data-feature-explorer]");
  if (fx) {
    let groups = [];
    let notes = {};
    try {
      groups = JSON.parse(fx.dataset.groups || "[]");
      notes = JSON.parse(fx.dataset.notes || "{}");
    } catch (e) {
      groups = [];
    }
    const list = fx.querySelector("[data-fg-list]");
    const panel = fx.querySelector("[data-fg-panel]");
    const max = Math.max(...groups.map((g) => g.n), 1);

    function show(g, btn) {
      list.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      const note = notes[g.group] || {};
      panel.innerHTML = `
        <span class="card__kicker">Group ${g.order} · ${g.n} features</span>
        <h3>${esc(g.label)}</h3>
        <p>${esc(note.what || "")}</p>
        ${note.why ? `<p class="why"><b>Why it may matter for education:</b> ${esc(note.why)}</p>` : ""}
        <p class="mb-0"><span class="field__label">Source files</span></p>
        <div class="feature-names">${g.sources.map((s) => `<code>${esc(s)}</code>`).join("")}</div>
        <p class="mt-4 mb-0"><span class="field__label">Example features (first 6 in the manifest)</span></p>
        <div class="feature-names">${g.examples.map((s) => `<code>${esc(s)}</code>`).join("")}</div>`;
    }

    groups.forEach((g, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "fg-btn";
      b.setAttribute("aria-pressed", "false");
      b.innerHTML = `<span class="fg-row"><span>${esc(g.label)}</span><span class="num muted">${g.n}</span></span>
        <span class="fg-bar"><span style="width:${((g.n / max) * 100).toFixed(1)}%"></span></span>`;
      b.addEventListener("click", () => show(g, b));
      list.appendChild(b);
      if (i === 0) show(g, b);
    });
  }

  /* Relation explorer (cards filter) ---------------------------------- */
  const rx = document.querySelector("[data-relation-filter]");
  if (rx) {
    const cards = document.querySelectorAll("[data-relation-kind]");
    rx.querySelectorAll("button").forEach((b) =>
      b.addEventListener("click", () => {
        const kind = b.dataset.kind;
        rx.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        cards.forEach((c) => {
          c.hidden = kind !== "all" && c.dataset.relationKind !== kind;
        });
      })
    );
  }
})();
