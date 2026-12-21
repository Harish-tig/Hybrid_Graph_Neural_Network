"""Build the website's pre-computed result files from the authoritative V4 outputs.

This is an OFFLINE build step. The Flask website never runs it and never imports
pandas, torch or scikit-learn. Run it only when the V4 outputs change.

Inputs (all V4, read-only):
  model/<key>/outputs/oof_predictions.csv                 out-of-fold predictions (z-scale)
  model/<key>/outputs/worst_50_subdistricts_2023_eligible.csv  V4's own back-transformed list (used as a check)
  archive/intermediate_results/graph_processed/nodes_pgi.parquet   unit-year node table (names, observed score)
  archive/intermediate_results/graph_processed/features_raw.parquet  data-quality flags (dq_has_satellite)
  archive/intermediate_results/graph_processed/crosswalk_pgi_to_census.csv

Outputs:
  model/<key>/outputs/ranked_2023.csv        one row per eligible 2023 unit, ranked best/worst by prediction
  results/graph/data_summary.json            node / eligibility / crosswalk counts
  results/comparison/priority_list_diagnostics.json   satellite-coverage and overlap diagnostics

Ranking methodology (unchanged from V4):
  * 2023 rows only, eligible rows only (district-broadcast rows excluded)
  * best  = highest predicted score, worst = lowest predicted score
  * original PGI scale: score = 43.9922 * z + 279.3358 (2023 eligible mean / population SD)

Usage (needs pandas + pyarrow, see scripts/requirements-prepare.txt):
  python scripts/prepare_outputs.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "model"
PROCESSED = ROOT / "archive" / "intermediate_results" / "graph_processed"
RESULTS = ROOT / "results"

MODELS = {
    "ridge": "Ridge",
    "mlp": "MLP",
    "gat_mlp_fusion": "GAT_MLP_Fusion",
    "graphsage_mlp": "GraphSage_MLP",
}

# Verified conversion for 2023 (mean and population SD of eligible 2023 overall scores).
Z_SCALE = 43.9922
Z_SHIFT = 279.3358
YEAR = 2023


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def require(path: Path) -> Path:
    if not path.exists():
        fail(f"required source file is missing: {path.relative_to(ROOT)} "
             "(do not substitute generated data; restore the V4 file instead)")
    return path


def check_conversion(nodes: pd.DataFrame) -> None:
    e = nodes[(nodes["year"] == YEAR) & nodes["eligible"]]
    mean, sd = float(e["overall_score"].mean()), float(e["overall_score"].std(ddof=0))
    if abs(mean - Z_SHIFT) > 5e-4 or abs(sd - Z_SCALE) > 5e-4:
        fail(f"conversion constants disagree with data: mean={mean:.4f}, sd={sd:.4f}")
    back = Z_SCALE * e["target_z"] + Z_SHIFT
    max_err = float(np.abs(back - e["overall_score"]).max())
    if max_err > 1e-3:
        fail(f"target_z does not back-transform to overall_score (max err {max_err:.2e})")
    print(f"conversion verified: mean={mean:.4f}, sd={sd:.4f}, max back-transform error={max_err:.1e}")


def build_ranked(key: str, nodes: pd.DataFrame, sat: np.ndarray) -> pd.DataFrame:
    out_dir = MODEL_DIR / key / "outputs"
    oof = pd.read_csv(require(out_dir / "oof_predictions.csv"))
    oof = oof[(oof["year"] == YEAR) & oof["eligible"].astype(bool)].copy()

    cols = ["node_idx", "state name", "dist name", "subdistrict name", "overall_score",
            "eligible", "year", "link_level"]
    df = oof[["node_idx", "pred_z"]].merge(nodes[cols], on="node_idx", how="left", validate="1:1")
    if df["overall_score"].isna().any():
        fail(f"{key}: some OOF rows did not join to nodes_pgi.parquet")
    if not (df["eligible"].all() and (df["year"] == YEAR).all()):
        fail(f"{key}: join produced non-eligible or non-{YEAR} rows")

    df["predicted_score"] = Z_SCALE * df["pred_z"] + Z_SHIFT
    df["actual_score"] = df["overall_score"].astype(float)
    df["difference"] = df["predicted_score"] - df["actual_score"]
    df["has_satellite"] = (sat[df["node_idx"].to_numpy()] > 0.5).astype(int)

    # Stable ranking: ties broken by node_idx so output is deterministic.
    df = df.sort_values(["predicted_score", "node_idx"], ascending=[True, True]).reset_index(drop=True)
    df["rank_worst"] = np.arange(1, len(df) + 1)
    df = df.sort_values(["predicted_score", "node_idx"], ascending=[False, True]).reset_index(drop=True)
    df["rank_best"] = np.arange(1, len(df) + 1)

    ranked = pd.DataFrame({
        "rank_worst": df["rank_worst"],
        "rank_best": df["rank_best"],
        "state": df["state name"].astype(str).str.strip(),
        "district": df["dist name"].astype(str).str.strip(),
        "subdistrict": df["subdistrict name"].astype(str).str.strip(),
        "predicted_score": df["predicted_score"].round(2),
        "actual_score": df["actual_score"].round(2),
        "difference": df["difference"].round(2),
        # Extra columns (not required by the spec) kept for transparency in the UI.
        "node_idx": df["node_idx"],
        "pred_z": df["pred_z"].round(6),
        "has_satellite": df["has_satellite"],
        "link_level": df["link_level"].astype(int),
    }).sort_values("rank_worst").reset_index(drop=True)

    # Cross-check against V4's own back-transformed worst-50 eligible list.
    ref = pd.read_csv(require(out_dir / "worst_50_subdistricts_2023_eligible.csv"))
    ref = ref.sort_values("pred_orig").head(50)
    ours = ranked.head(50)
    same_set = set(ref["node_idx"]) == set(ours["node_idx"])
    merged = ours.merge(ref[["node_idx", "pred_orig", "observed_orig"]], on="node_idx")
    max_pred_diff = float(np.abs(merged["predicted_score"] - merged["pred_orig"]).max())
    max_obs_diff = float(np.abs(merged["actual_score"] - merged["observed_orig"]).max())
    if not same_set or max_pred_diff > 0.01 or max_obs_diff > 0.01:
        fail(f"{key}: worst-50 disagrees with V4 list (same_set={same_set}, "
             f"pred diff={max_pred_diff:.4f}, obs diff={max_obs_diff:.4f})")
    print(f"{MODELS[key]:15s} rows={len(ranked)}  worst-50 matches V4 list "
          f"(max |pred diff|={max_pred_diff:.4f})")

    ranked.to_csv(out_dir / "ranked_2023.csv", index=False)
    return ranked


def priority_diagnostics(rankings: dict, nodes: pd.DataFrame, sat: np.ndarray) -> dict:
    e = nodes[(nodes["year"] == YEAR) & nodes["eligible"]]
    obs50 = e.sort_values(["overall_score", "node_idx"]).head(50)
    cut = float(obs50["overall_score"].max())
    out = {
        "description": "Derived from V4 oof_predictions.csv, nodes_pgi.parquet and features_raw.parquet "
                       "(dq_has_satellite) by scripts/prepare_outputs.py. 2023 eligible units only.",
        "n_eligible_2023": int(len(e)),
        "all_eligible_no_satellite_share": round(float((sat[e["node_idx"]] < 0.5).mean()), 4),
        "observed_bottom50_no_satellite_share": round(float((sat[obs50["node_idx"]] < 0.5).mean()), 4),
        "observed_bottom50_cutoff_score": round(cut, 2),
        "observed_units_tied_at_cutoff": int((e["overall_score"] == cut).sum()),
        "models": {},
    }
    for key, r in rankings.items():
        w50 = r.head(50)
        out["models"][key] = {
            "predicted_worst50_no_satellite_share": round(float((w50["has_satellite"] == 0).mean()), 4),
            "overlap_with_observed_bottom50": int(len(set(w50["node_idx"]) & set(obs50["node_idx"]))),
        }
    return out


def data_summary(nodes: pd.DataFrame) -> dict:
    cw = pd.read_csv(require(PROCESSED / "crosswalk_pgi_to_census.csv"))
    by_year = {}
    for y, g in nodes.groupby("year"):
        by_year[str(int(y))] = {
            "unit_nodes": int(len(g)),
            "eligible": int(g["eligible"].sum()),
            "district_broadcast": int(g["district_broadcast"].sum()),
            "states": int(g["state_norm"].nunique()),
            "districts": int(g[["state_norm", "dist_norm"]].drop_duplicates().shape[0]),
        }
    bc = nodes[nodes["district_broadcast"]]
    lvl = cw["link_level"].value_counts().sort_index()

    # Label granularity among ELIGIBLE rows. V4 flags a district as broadcast only when
    # it has >= 2 units and exactly one unique score (common/data.py); districts where
    # most, but not all, units share a score remain eligible. Measure how often that happens.
    granularity = {}
    for y, g in nodes[nodes["eligible"]].groupby("year"):
        k = g.groupby(["state_norm", "dist_norm", "overall_score"]).size()
        shared = g.merge(k.rename("k").reset_index(), on=["state_norm", "dist_norm", "overall_score"])
        per_d = g.groupby(["state_norm", "dist_norm"])["overall_score"].nunique()
        granularity[str(int(y))] = {
            "eligible_rows": int(len(g)),
            "districts": int(per_d.shape[0]),
            "distinct_district_score_values": int(len(k)),
            "rows_sharing_score_within_district": int((shared["k"] > 1).sum()),
            "median_distinct_scores_per_district": float(per_d.median()),
        }
    return {
        "description": "Derived from V4 nodes_pgi.parquet and crosswalk_pgi_to_census.csv by scripts/prepare_outputs.py.",
        "unit_nodes": int(len(nodes)),
        "eligible": int(nodes["eligible"].sum()),
        "district_broadcast": int(nodes["district_broadcast"].sum()),
        "broadcast_districts_2023": int(bc[["state_norm", "dist_norm"]].drop_duplicates().shape[0]),
        "by_year": by_year,
        "broadcast_rule": "district has >= 2 units in a year and exactly one unique overall_score",
        "label_granularity_eligible": granularity,
        "crosswalk": {
            "unique_pgi_units": int(len(cw)),
            "by_level": {f"L{int(k)}": int(v) for k, v in lvl.items()},
            "pct_level_le_2": round(float((cw["link_level"] <= 2).mean() * 100), 2),
            "pct_level_le_3": round(float((cw["link_level"] <= 3).mean() * 100), 2),
            "methods": {str(k): int(v) for k, v in cw["link_method"].value_counts().items()},
        },
    }


def main() -> None:
    nodes = pd.read_parquet(require(PROCESSED / "nodes_pgi.parquet"))
    feats = pd.read_parquet(require(PROCESSED / "features_raw.parquet"), columns=["dq_has_satellite"])
    if len(feats) != len(nodes):
        fail("features_raw.parquet and nodes_pgi.parquet row counts differ")
    if not (nodes["node_idx"].to_numpy() == np.arange(len(nodes))).all():
        fail("nodes_pgi.parquet node_idx is not the row index")
    sat = feats["dq_has_satellite"].fillna(0).to_numpy()

    check_conversion(nodes)
    rankings = {key: build_ranked(key, nodes, sat) for key in MODELS}

    (RESULTS / "comparison").mkdir(parents=True, exist_ok=True)
    (RESULTS / "graph").mkdir(parents=True, exist_ok=True)
    diag = priority_diagnostics(rankings, nodes, sat)
    (RESULTS / "comparison" / "priority_list_diagnostics.json").write_text(json.dumps(diag, indent=2))
    summ = data_summary(nodes)
    (RESULTS / "graph" / "data_summary.json").write_text(json.dumps(summ, indent=2))
    print(json.dumps(diag, indent=2))
    print(f"crosswalk L<=3 {summ['crosswalk']['pct_level_le_3']}%, L<=2 {summ['crosswalk']['pct_level_le_2']}%")


if __name__ == "__main__":
    main()
