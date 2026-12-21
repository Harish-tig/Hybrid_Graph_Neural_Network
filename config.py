"""Central configuration for the PGI Hybrid GNN research website.

All paths are relative to the application root so the project can be cloned
anywhere. Nothing here points into archive/: the website must run without it.
"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent

MODEL_DIR: Path = BASE_DIR / "model"
RESULTS_DIR: Path = BASE_DIR / "results"
WEB_DATA_DIR: Path = BASE_DIR / "web_data"
STATIC_DIR: Path = BASE_DIR / "static"
SVG_DIR: Path = STATIC_DIR / "images"

# ---------------------------------------------------------------------------
# Models: order is the display order everywhere on the site.
# key -> V4 name used inside the result files.
# ---------------------------------------------------------------------------
MODELS: dict[str, str] = {
    "ridge": "Ridge",
    "mlp": "MLP",
    "gat_mlp_fusion": "GAT_MLP_Fusion",
    "graphsage_mlp": "GraphSage_MLP",
}
MODEL_KEYS: tuple[str, ...] = tuple(MODELS)
GRAPH_MODELS: tuple[str, ...] = ("gat_mlp_fusion", "graphsage_mlp")

# ---------------------------------------------------------------------------
# Try Model (/api/run) — serves saved predictions only, never inference.
# ---------------------------------------------------------------------------
PREDICTION_YEAR: int = 2023
RUN_N_MIN: int = 5
RUN_N_MAX: int = 25
RUN_N_DEFAULT: int = 10
RUN_MODES: tuple[str, ...] = ("best", "worst")
RUN_LABEL: str = "Showing saved output from this model's 2023 run."
RANKED_FILENAME: str = "ranked_2023.csv"

# 2023 z-score -> original PGI scale (eligible 2023 mean and population SD).
# Verified against nodes_pgi.parquet by scripts/prepare_outputs.py.
Z_SCALE: float = 43.9922
Z_SHIFT: float = 279.3358

# ---------------------------------------------------------------------------
# Navigation. Every entry is an independent Flask route + template.
# ---------------------------------------------------------------------------
NAV_PRIMARY: tuple[dict, ...] = (
    {"endpoint": "intro", "label": "Introduction"},
    {"endpoint": "details", "label": "Model", "also": ("try_model",)},
    {"endpoint": "conclusion", "label": "Conclusion"},
)

NAV_MENU: tuple[dict, ...] = (
    {"endpoint": "intro", "label": "Introduction", "num": "01",
     "desc": "Problem, motivation and research objective"},
    {"endpoint": "try_model", "label": "Try Model", "num": "02",
     "desc": "Explore saved 2023 predictions from each model"},
    {"endpoint": "details", "label": "Model Details", "num": "03",
     "desc": "Architectures of the four models"},
    {"endpoint": "data", "label": "Data", "num": "04",
     "desc": "Sources, crosswalk, features and exclusions"},
    {"endpoint": "comparison", "label": "Model Comparison", "num": "05",
     "desc": "Metrics, confidence intervals, ablation, fairness"},
    {"endpoint": "journey", "label": "Research Journey", "num": "06",
     "desc": "How the project evolved from V1 to V4"},
)

NAV_DEEP_DIVES: tuple[dict, ...] = (
    {"endpoint": "graph", "label": "Graph Representation", "num": "07",
     "desc": "From a table of regions to a multi-relational graph"},
    {"endpoint": "architecture", "label": "Proposed Architecture", "num": "08",
     "desc": "The hybrid feature + graph framework, step by step"},
    {"endpoint": "conclusion", "label": "Conclusion", "num": "09",
     "desc": "What the evidence shows and what comes next"},
)


class Config:
    """Flask configuration. Override with environment variables where noted."""

    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-only-not-secret")
    JSON_SORT_KEYS = False
    # Static assets are versioned by content rarely; one hour is a safe default.
    SEND_FILE_MAX_AGE_DEFAULT = int(os.environ.get("STATIC_MAX_AGE", "3600"))
    TEMPLATES_AUTO_RELOAD = os.environ.get("FLASK_DEBUG") == "1"
