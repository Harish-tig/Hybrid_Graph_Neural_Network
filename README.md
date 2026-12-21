# PGI Hybrid GNN — research website

A multi-page Flask website that presents the **V4 PGI Hybrid GNN study**: research into
whether hybrid Graph Neural Networks, which learn from a region's own characteristics and
from its relationships with other regions, help analyse school education across India's
sub-districts using the Performance Grading Index (PGI) 2021–2023.

> Understanding regional education requires understanding the relationships between
> regions. Graph Neural Networks provide a framework for learning from both regional
> characteristics and the connections that link them.

The site shows **saved results only**. It imports no machine-learning library, never loads
a model checkpoint and never runs inference. The *Try Model* page reads each model's
pre-computed, out-of-fold 2023 predictions.

## Headline results (V4, authoritative)

| Model | RMSE (z) | R² | Spearman | Params |
|---|---|---|---|---|
| Ridge | 0.4718 | 0.7774 | 0.8724 | 648 |
| MLP | 0.4535 | 0.7943 | 0.8855 | 201,031 |
| GAT_MLP_Fusion | 0.4473 | 0.7999 | 0.8875 | 114,633 |
| GraphSage_MLP | 0.4461 | 0.8010 | 0.8876 | 243,783 |

- GraphSage_MLP − MLP RMSE: **−0.0074**, 95% CI [−0.0116, −0.0034] (significant; Spearman difference not significant).
- GAT_MLP_Fusion − GraphSage_MLP: +0.0013 [−0.0042, 0.0069] (not significant).
- MLP − Ridge: −0.0182 [−0.0294, −0.0063] (significant).
- Graph ablation (GAT): no graph 0.4580 → R1+R2 0.4542 → +R3 0.4482; random graph 0.4577.
  **The graph gain is small. The random-graph control gives no gain.**

Source: `results/comparison/` (copied unchanged from the V4 experiment).

## Pages

| Route | Page | Content |
|---|---|---|
| `/` | Introduction | Problem, research objective, proposed solution, why GNNs, expected outcome, evidence so far |
| `/try-model` | Try Model | Pick a model, 5–25 units and Best/Worst; view saved 2023 predictions as a table and chart |
| `/details` | Model Details | Layer-by-layer architecture, inputs, role, behaviour and limitations of all four models |
| `/data` | Data | Sources, PGI data, geography, crosswalk, target, features, feature-group explorer, graph construction, nodes, the eight relations, exclusions, why a graph |
| `/comparison` | Model Comparison | Metric explorer, 95% CIs, paired bootstrap, ranking precision, graph ablation, fairness audit, priority-list diagnostics, sensitivity, saved figures, caveats |
| `/journey` | Research Journey | V1 → V2 → V2.3 → V2.4 → V3 (superseded) → V4 |
| `/graph` | Graph Representation | From a table to a graph: nodes, hubs, time, relations, message passing, graph tests |
| `/architecture` | Proposed Architecture | The general hybrid framework, its two implementations and the evaluation protocol |
| `/conclusion` | Conclusion | Caveats, what was and was not demonstrated, appropriate use, future hypotheses |

Navigation: the navbar links Introduction, Model (→ Model Details) and Conclusion; the
hamburger menu lists Introduction, Try Model, Model Details, Data, Model Comparison and
Research Journey, followed by the two deep-dive pages and Conclusion.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app run                 # http://127.0.0.1:5000
```

See [SETUP.md](SETUP.md) for details, production serving and the optional offline data-preparation step.

## API

All endpoints are read-only `GET` requests returning JSON.

### `GET /api/run?model=<key>&n=<5..25>&mode=<best|worst>`

Returns saved 2023 predictions for eligible units, ranked by predicted score.

| Parameter | Values |
|---|---|
| `model` | `ridge`, `mlp`, `gat_mlp_fusion`, `graphsage_mlp` (case-insensitive) |
| `n` | whole number from 5 to 25 |
| `mode` | `best` (highest predicted first) or `worst` (lowest predicted first) |

```json
{
  "model": "graphsage_mlp", "model_name": "GraphSage_MLP", "year": 2023,
  "mode": "worst", "n": 5, "eligible_units": 2311,
  "label": "Showing saved output from this model's 2023 run.",
  "source": "model/graphsage_mlp/outputs/ranked_2023.csv",
  "rows": [
    {"rank": 1, "state": "MEGHALAYA", "district": "EAST KHASI HILLS", "subdistrict": "MAWKYNREW",
     "predicted_score": 180.12, "actual_score": 228.57, "difference": -48.45,
     "has_satellite": 0, "link_level": 1}
  ]
}
```

`difference = predicted_score − actual_score`, on the original PGI scale.
`has_satellite = 0` means the unit has no satellite record. `link_level` is the crosswalk level (1–4).

Errors: **400** for an invalid model, mode or `n`, with every problem listed:

```json
{"error": "invalid request", "details": ["n must be between 5 and 25"]}
```

**503** if a model's `ranked_2023.csv` is missing (run `scripts/prepare_outputs.py`).

### Other endpoints

| Endpoint | Returns |
|---|---|
| `GET /api/comparison` | Overall metrics, paired bootstrap, ablation, sensitivity, list overlap, priority diagnostics and per-model metrics |
| `GET /api/graph` | Relation summary, graph tests, data summary, feature groups and crosswalk coverage by state |
| `GET /api/content/<name>` | The narrative JSON of a page (`intro`, `models`, `details`, `data`, `graph`, `architecture`, `comparison`, `journey`, `conclusion`, `labels`) |
| `GET /figures/<model>/<file>.png` | One of the PNG charts saved by a V4 model run (whitelisted; nothing else in `model/` is served) |

## How the saved predictions work

1. During V4 cross-validation every unit-year received an out-of-fold prediction on the
   within-year z-scale (`model/<key>/outputs/oof_predictions.csv`).
2. `scripts/prepare_outputs.py` (offline) keeps 2023 eligible rows, joins unit names from
   the V4 node table, converts to the PGI scale with `score = 43.9922 × z + 279.3358`
   (verified against the data), computes the difference and both rank orders, and writes
   `model/<key>/outputs/ranked_2023.csv`. It cross-checks its worst-50 list against V4's own.
3. At start-up the website loads the four CSVs once (standard-library `csv`) and serves
   slices of them from `/api/run`.

## Project structure

```
Flask_GNN/
├── app.py                  Flask app: page routes, API, figure whitelist, error pages
├── config.py               Paths, model registry, Try Model limits, navigation
├── results_store.py        Loads saved V4 result files once (stdlib only)
├── requirements.txt        Pinned runtime dependencies (Flask stack only)
├── templates/              base.html, components/ (macros), pages/ (one per route)
├── static/
│   ├── css/                style, components, pages, responsive
│   ├── js/                 navigation, charts, main, try_model, comparison, data_visualization
│   ├── fonts/              Ubuntu Sans / Mono (local, with licence)
│   └── images/             branding/, architecture/ (+ relations/), models/, general/ (SVG), data/ (V4 PNGs)
├── web_data/               Narrative text for each page (JSON)
├── model/<key>/            V4 final checkpoint + preprocessor (not loaded), run summary, config, model card,
│   ├── outputs/            V4 result CSVs + generated ranked_2023.csv
│   └── charts/             V4 PNG figures
├── results/                comparison/, graph/, VERIFICATION_REPORT.{json,md}
├── scripts/                prepare_outputs.py (offline), build_svgs.py, requirements-prepare.txt
└── archive/                Research material, not used at runtime and git-ignored (see archive/README.md)
```

## Limitations

- **Predictions are pre-computed.** Nothing is trained or inferred on the website.
- **Graph contribution is small.** Only GraphSage_MLP vs MLP has an RMSE difference whose
  95% CI excludes zero; no graph-vs-MLP Spearman difference is significant.
- **Priority lists reflect data gaps.** 74% of GraphSage_MLP's 2023 worst-50 has no satellite
  record, vs 52% of the observed bottom 50 and 46% of all eligible 2023 units; only ~15 of its
  worst 50 are in the observed bottom 50.
- **2023 label granularity.** 2,144 of 2,311 eligible 2023 units share their exact score with
  another unit in the same district, so 2023 sub-district comparisons are approximate.
- **Fairness.** About 40 of 59 groups are flagged for every model (mostly selection-rate flags).
- **Field verification is required.** The site is a decision-support prototype; it does not
  allocate resources or make policy decisions.
- Two V4 figures carry known display issues, noted in their captions: L4 state polygons on the
  maps, and a misaligned signed-error panel in `fairness_chart.png`.

## Data and licences

Source data (PGI reports, SHRUG/Census 2011, Mission Antyodaya, terrain, vegetation,
satellite aggregates, scheduled-area status) are not distributed with this repository; the
archive holds them locally. Fonts: Ubuntu Sans and Ubuntu Sans Mono under the Ubuntu Font
Licence 1.0 (`static/fonts/LICENCE-ubuntu-font.txt`).
