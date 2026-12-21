"""Read-only, in-memory access to the saved V4 result files.

Uses only the Python standard library (csv, json). Every file is read once when
the app starts and cached for the life of the process. Missing files are
recorded in ``ResultStore.missing`` and surfaced gracefully instead of crashing
the site. No model checkpoint is ever opened here.
"""
from __future__ import annotations

import csv
import json
import logging
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import config

log = logging.getLogger(__name__)

# Human-readable labels for V4 identifiers.
RELATION_LABELS = {
    "R1_Contiguity": "Contiguity",
    "R2_Spatial_kNN": "Spatial kNN",
    "R3_Admin_Hierarchy": "Administrative hierarchy",
    "R4_Cross_State": "Cross-state",
    "R5_Infra_Sim": "Infrastructure similarity",
    "R6_Terrain_Climate_Sim": "Terrain & climate similarity",
    "R7_Governance_Regime": "Governance regime",
    "R8_Temporal": "Temporal",
}
GROUP_LABELS = {
    "1_scale_school_comp": "Scale & school composition",
    "2_school_infra_learning": "School infrastructure & learning",
    "3_health_nutrition": "Health & nutrition",
    "4_basic_services_conn": "Basic services & connectivity",
    "5_economy_livelihood": "Economy & livelihood",
    "6_governance_capacity": "Governance capacity",
    "7_demography_size": "Demography & size",
    "8_terrain_remoteness": "Terrain & remoteness",
    "9_environment_climate": "Environment & climate",
    "10_federal_institutional": "Federal & institutional",
    "11_data_quality": "Data quality",
}
ABLATION_LABELS = {
    "no_graph": "No graph",
    "R1_R2": "R1 + R2",
    "+R3": "+ R3",
    "+R4": "+ R4",
    "+R5_R6": "+ R5, R6",
    "+R7": "+ R7",
    "+R8_full": "+ R8 (full)",
    "random_graph_same_degree": "Random graph",
}


def _num(value: str) -> Any:
    """Convert a CSV cell to int/float/bool/None where it is unambiguous."""
    if value is None:
        return None
    v = value.strip()
    if v == "" or v.lower() in {"nan", "none", "null"}:
        return None
    if v in {"True", "False"}:
        return v == "True"
    try:
        if v.lstrip("-").isdigit():
            return int(v)
        f = float(v)
        return None if math.isnan(f) else f
    except ValueError:
        return value


def _clean(obj: Any) -> Any:
    """Replace NaN/inf floats with None so payloads are valid JSON."""
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    return obj


class ResultStore:
    """Loads every result file the website needs, once."""

    def __init__(self) -> None:
        self.missing: list[str] = []
        self.models: dict[str, dict] = {}
        self.ranked: dict[str, dict[str, list[dict]]] = {}
        self._load_models()
        self.comparison = self._load_comparison()
        self.graph = self._load_graph()
        self.verification = self._json(config.RESULTS_DIR / "VERIFICATION_REPORT.json") or {}
        if self.missing:
            log.warning("Missing result files: %s", ", ".join(self.missing))

    # ----------------------------------------------------------------- helpers
    def _rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(config.BASE_DIR))
        except ValueError:
            return str(path)

    def _csv(self, path: Path) -> list[dict]:
        if not path.exists():
            self.missing.append(self._rel(path))
            return []
        with path.open(newline="", encoding="utf-8") as fh:
            return [{k: _num(v) for k, v in row.items()} for row in csv.DictReader(fh)]

    def _json(self, path: Path) -> Any:
        if not path.exists():
            self.missing.append(self._rel(path))
            return None
        # Python's json accepts the NaN literals V4 wrote; _clean removes them.
        return _clean(json.loads(path.read_text(encoding="utf-8")))

    # ------------------------------------------------------------------ models
    def _load_models(self) -> None:
        for key, name in config.MODELS.items():
            mdir = config.MODEL_DIR / key
            out = mdir / "outputs"
            metrics = self._csv(out / "metrics.csv")
            fairness = self._csv(out / "fairness_audit.csv")
            self.models[key] = {
                "key": key,
                "name": name,
                "metrics": {r["scope"]: r for r in metrics},
                "ranking": self._csv(out / "ranking_metrics.csv"),
                "district": self._csv(out / "district_metrics.csv"),
                "feature_importance": [
                    {**r, "label": GROUP_LABELS.get(r["group"], r["group"])}
                    for r in self._csv(out / "feature_importance.csv")
                ],
                "relation_weights": [
                    {**r, "label": RELATION_LABELS.get(r["relation"], r["relation"])}
                    for r in (self._csv(out / "relation_weights.csv")
                              if key in config.GRAPH_MODELS else [])
                ],
                "fairness": fairness,
                "fairness_summary": self._fairness_summary(fairness),
                "run_summary": self._json(mdir / "run_summary.json") or {},
                "final_config": (self._json(mdir / "final_config.json") or {})
                if (mdir / "final_config.json").exists() else {},
                "charts": sorted(p.name for p in (mdir / "charts").glob("*.png"))
                if (mdir / "charts").exists() else [],
            }
            self._load_ranked(key, out / config.RANKED_FILENAME)

    def _load_ranked(self, key: str, path: Path) -> None:
        rows = self._csv(path)
        if not rows:
            return
        keep = ("state", "district", "subdistrict", "predicted_score", "actual_score",
                "difference", "has_satellite", "link_level")
        slim = [{**{k: r.get(k) for k in keep},
                 "rank_worst": r["rank_worst"], "rank_best": r["rank_best"]} for r in rows]
        self.ranked[key] = {
            "worst": sorted(slim, key=lambda r: r["rank_worst"]),
            "best": sorted(slim, key=lambda r: r["rank_best"]),
        }

    @staticmethod
    def _fairness_summary(rows: list[dict]) -> dict:
        if not rows:
            return {}
        bias = [r for r in rows if r.get("flag_bias_gt_025sd")]
        sel = [r for r in rows if r.get("flag_sel_ratio_gt_15x")]
        return {
            "total_groups": len(rows),
            "flagged": sum(1 for r in rows if r.get("flagged")),
            "bias_flags": len(bias),
            "selection_flags": len(sel),
            "bias_groups": [
                {"dimension": r["dimension"], "group": r["group"], "n_rows": r["n_rows"],
                 "mean_signed_err_z": r["mean_signed_err_z"]} for r in bias
            ],
            "max_abs_signed_err_z": max(abs(r["mean_signed_err_z"] or 0) for r in rows),
        }

    # -------------------------------------------------------------- comparison
    def _load_comparison(self) -> dict:
        cdir = config.RESULTS_DIR / "comparison"
        name_to_key = {v: k for k, v in config.MODELS.items()}
        overall = self._csv(cdir / "model_comparison.csv")
        for r in overall:
            r["key"] = name_to_key.get(r["model"], r["model"])
        overall.sort(key=lambda r: config.MODEL_KEYS.index(r["key"]) if r["key"] in config.MODEL_KEYS else 99)

        gat_out = config.MODEL_DIR / "gat_mlp_fusion" / "outputs"
        ablation = [{**r, "label": ABLATION_LABELS.get(r["stage"], r["stage"])}
                    for r in self._csv(gat_out / "graph_ablation.csv")]
        return {
            "overall": overall,
            "paired": self._csv(cdir / "paired_bootstrap_diffs.csv"),
            "overlap": self._json(cdir / "worst_list_overlap.json") or {},
            "priority": self._json(cdir / "priority_list_diagnostics.json") or {},
            "ablation": ablation,
            "sensitivity": self._csv(gat_out / "sensitivity_runs.csv"),
        }

    # ------------------------------------------------------------------- graph
    def _load_graph(self) -> dict:
        gdir = config.RESULTS_DIR / "graph"
        relations = [{**r, "label": RELATION_LABELS.get(r["relation"], r["relation"]),
                      "code": r["relation"].split("_")[0]}
                     for r in self._csv(gdir / "relation_summary.csv")]
        manifest = self._csv(gdir / "feature_manifest.csv")
        groups: dict[str, dict] = defaultdict(lambda: {"n": 0, "sources": Counter(), "examples": []})
        for row in manifest:
            g = groups[row["group"]]
            g["n"] += 1
            g["sources"][row["source_file"]] += 1
            if len(g["examples"]) < 6:
                g["examples"].append(row["feature"])
        feature_groups = sorted(
            ({"group": k, "label": GROUP_LABELS.get(k, k), "n": v["n"],
              "order": int(k.split("_")[0]),
              "sources": [s for s, _ in v["sources"].most_common()],
              "examples": v["examples"]} for k, v in groups.items()),
            key=lambda d: d["order"])
        return {
            "relations": relations,
            "tests": self._json(gdir / "graph_tests.json") or {},
            "summary": self._json(gdir / "data_summary.json") or {},
            "feature_groups": feature_groups,
            "n_features": len(manifest),
            "crosswalk_by_state": self._csv(gdir / "crosswalk_coverage_by_state.csv"),
        }

    # ------------------------------------------------------------------ public
    def run(self, key: str, mode: str, n: int) -> list[dict] | None:
        ranked = self.ranked.get(key)
        if ranked is None:
            return None
        rank_field = "rank_worst" if mode == "worst" else "rank_best"
        return [{"rank": r[rank_field], **{k: r[k] for k in (
            "state", "district", "subdistrict", "predicted_score", "actual_score",
            "difference", "has_satellite", "link_level")}} for r in ranked[mode][:n]]

    def n_ranked(self, key: str) -> int:
        return len(self.ranked.get(key, {}).get("worst", []))

    def comparison_payload(self) -> dict:
        models = {k: {
            "name": m["name"],
            "per_year": [m["metrics"][s] for s in ("year_2021", "year_2022", "year_2023")
                         if s in m["metrics"]],
            "ranking": m["ranking"],
            "district": m["district"],
            "fairness_summary": m["fairness_summary"],
            "feature_importance": m["feature_importance"],
            "relation_weights": m["relation_weights"],
        } for k, m in self.models.items()}
        return _clean({"source": "V4 result files (see /results and /model/<key>/outputs)",
                       **self.comparison, "models": models})

    def graph_payload(self) -> dict:
        return _clean(self.graph)
