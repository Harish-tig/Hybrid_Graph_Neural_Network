"""PGI Hybrid GNN — research communication website (Flask).

Serves independent pages explaining the V4 research and a read-only API over
saved model outputs. No machine-learning library is imported and no model
checkpoint is loaded: the Try Model page displays pre-computed 2023 predictions.

Run:  flask --app app run   (or)   python app.py
"""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory, url_for
from markupsafe import Markup

import config
from results_store import ResultStore

log = logging.getLogger(__name__)

# Every page is its own route and template. (endpoint, URL, template, web_data file)
PAGES: tuple[tuple[str, str, str, str | None], ...] = (
    ("intro", "/", "pages/intro.html", "intro.json"),
    ("try_model", "/try-model", "pages/try_model.html", "models.json"),
    ("details", "/details", "pages/details.html", "details.json"),
    ("data", "/data", "pages/data.html", "data.json"),
    ("graph", "/graph", "pages/graph.html", "graph.json"),
    ("architecture", "/architecture", "pages/architecture.html", "architecture.json"),
    ("comparison", "/comparison", "pages/comparison.html", "comparison.json"),
    ("journey", "/journey", "pages/journey.html", "journey.json"),
    ("conclusion", "/conclusion", "pages/conclusion.html", "conclusion.json"),
)


@lru_cache(maxsize=None)
def load_content(filename: str) -> dict:
    """Load narrative JSON from web_data/ once (cached)."""
    path = config.WEB_DATA_DIR / filename
    if not path.exists():
        log.error("web_data file missing: %s", filename)
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _read_svg(rel_path: str) -> str:
    path = (config.SVG_DIR / rel_path).resolve()
    if config.SVG_DIR.resolve() not in path.parents or path.suffix != ".svg" or not path.exists():
        log.warning("SVG not found or not allowed: %s", rel_path)
        return ""
    return path.read_text(encoding="utf-8")


def inline_svg(rel_path: str, css_class: str = "", label: str | None = None) -> Markup:
    """Inline an SVG from static/images so page CSS can style and animate it."""
    svg = _read_svg(rel_path)
    if not svg:
        return Markup('<div class="svg-missing" role="img" aria-label="Illustration unavailable"></div>')
    attrs = f' class="inline-svg {css_class}"'.rstrip()
    if label:
        safe = Markup.escape(label)
        attrs += f' role="img" aria-label="{safe}"'
    else:
        attrs += ' aria-hidden="true" focusable="false"'
    return Markup(svg.replace("<svg", f"<svg{attrs}", 1))


def create_app() -> Flask:
    app = Flask(__name__, static_folder=str(config.STATIC_DIR), template_folder="templates")
    app.config.from_object(config.Config)

    store = ResultStore()
    app.extensions["results"] = store

    # ------------------------------------------------------------ templating
    @app.context_processor
    def inject_globals() -> dict:
        return {
            "nav_primary": config.NAV_PRIMARY,
            "nav_menu": config.NAV_MENU,
            "nav_deep": config.NAV_DEEP_DIVES,
            "labels": load_content("labels.json"),
            "svg": inline_svg,
            "model_keys": config.MODEL_KEYS,
            "model_names": config.MODELS,
            "current_endpoint": request.endpoint,
            "results_missing": store.missing,
        }

    @app.template_filter("fmt")
    def fmt(value, digits: int = 4, pct: bool = False, sign: bool = False) -> str:
        if value is None or value == "":
            return "—"
        try:
            v = float(value) * (100 if pct else 1)
        except (TypeError, ValueError):
            return str(value)
        text = f"{v:+.{digits}f}" if sign else f"{v:.{digits}f}"
        return text.replace("-", "−") + ("%" if pct else "")

    @app.template_filter("thousands")
    def thousands(value) -> str:
        try:
            return f"{int(value):,}"
        except (TypeError, ValueError):
            return "—"

    # ------------------------------------------------------------------ pages
    def make_view(endpoint: str, template: str, content_file: str | None):
        def view():
            return render_template(
                template,
                content=load_content(content_file) if content_file else {},
                store=store,
                run_cfg={"min": config.RUN_N_MIN, "max": config.RUN_N_MAX,
                         "default": config.RUN_N_DEFAULT, "label": config.RUN_LABEL,
                         "year": config.PREDICTION_YEAR},
            )
        view.__name__ = endpoint
        return view

    for endpoint, rule, template, content_file in PAGES:
        app.add_url_rule(rule, endpoint, make_view(endpoint, template, content_file))

    # -------------------------------------------------------------------- API
    @app.get("/api/run")
    def api_run():
        """Return saved 2023 rankings. Never loads checkpoints or runs inference."""
        model = (request.args.get("model") or "").strip().lower()
        mode = (request.args.get("mode") or "").strip().lower()
        n_raw = (request.args.get("n") or "").strip()

        errors = []
        if model not in config.MODELS:
            errors.append(f"model must be one of: {', '.join(config.MODEL_KEYS)}")
        if mode not in config.RUN_MODES:
            errors.append("mode must be 'best' or 'worst'")
        if not n_raw.isdigit():
            errors.append(f"n must be a whole number between {config.RUN_N_MIN} and {config.RUN_N_MAX}")
            n = None
        else:
            n = int(n_raw)
            if not config.RUN_N_MIN <= n <= config.RUN_N_MAX:
                errors.append(f"n must be between {config.RUN_N_MIN} and {config.RUN_N_MAX}")
        if errors:
            return jsonify({"error": "invalid request", "details": errors}), 400

        rows = store.run(model, mode, n)
        if rows is None:
            return jsonify({"error": "saved output unavailable",
                            "details": [f"model/{model}/outputs/{config.RANKED_FILENAME} is missing; "
                                        "run scripts/prepare_outputs.py"]}), 503
        return jsonify({
            "model": model,
            "model_name": config.MODELS[model],
            "year": config.PREDICTION_YEAR,
            "mode": mode,
            "n": n,
            "label": config.RUN_LABEL,
            "eligible_units": store.n_ranked(model),
            "source": f"model/{model}/outputs/{config.RANKED_FILENAME}",
            "rows": rows,
        })

    @app.get("/api/comparison")
    def api_comparison():
        return jsonify(store.comparison_payload())

    @app.get("/api/graph")
    def api_graph():
        return jsonify(store.graph_payload())

    @app.get("/api/content/<name>")
    def api_content(name: str):
        allowed = {Path(p[3]).stem for p in PAGES if p[3]} | {"labels"}
        if name not in allowed:
            abort(404)
        return jsonify(load_content(f"{name}.json"))

    # ---------------------------------------------------- model chart images
    @app.get("/figures/<model>/<path:filename>")
    def model_figure(model: str, filename: str):
        """Serve only the PNG charts in model/<key>/charts — nothing else."""
        if model not in config.MODELS or filename not in store.models[model]["charts"]:
            abort(404)
        return send_from_directory(config.MODEL_DIR / model / "charts", filename,
                                   max_age=app.config["SEND_FILE_MAX_AGE_DEFAULT"])

    @app.template_global()
    def figure_url(model: str, filename: str) -> str | None:
        if filename in store.models.get(model, {}).get("charts", []):
            return url_for("model_figure", model=model, filename=filename)
        return None

    # ---------------------------------------------------------------- errors
    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "not found"}), 404
        return render_template("pages/error.html", code=404,
                               message="This page does not exist."), 404

    @app.errorhandler(500)
    def server_error(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "internal server error"}), 500
        return render_template("pages/error.html", code=500,
                               message="Something went wrong while rendering this page."), 500

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        return resp

    return app


app = create_app()

if __name__ == "__main__":
    import os
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", "5000")),
            debug=os.environ.get("FLASK_DEBUG") == "1")
