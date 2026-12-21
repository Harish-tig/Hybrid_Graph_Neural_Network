# Setup

Every command below was run on Linux with Python 3.12.3. On Windows, replace
`source .venv/bin/activate` with `.venv\Scripts\activate`.

## 0. Get the code

```bash
git clone https://github.com/Harish-tig/Hybrid_Graph_Neural_Network.git
cd Hybrid_Graph_Neural_Network
```

`archive/` and the datasets are stored with Git LFS. The website does not need them, but
step 3 does; to fetch them, install Git LFS and run `git lfs install && git lfs pull`.

## 1. Run the website

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app run
```

Open <http://127.0.0.1:5000>. Alternatively `python app.py`, which reads `HOST`, `PORT`
and `FLASK_DEBUG` from the environment (see `.env.example`):

```bash
PORT=5077 python app.py
flask --app app run --debug                  # development: reloader and debugger
```

The website needs only what is in this repository: `model/`, `results/`, `static/`,
`templates/`, `web_data/`. It does **not** need `archive/`, PyTorch or scikit-learn.

### Check that it works

```bash
flask --app app routes
curl "http://127.0.0.1:5000/api/run?model=graphsage_mlp&n=5&mode=worst"
curl -i "http://127.0.0.1:5000/api/run?model=mlp&n=26&mode=best"   # → 400
```

If a result file is missing, the server logs `Missing result files: …`, every page shows a
notice, and `/api/run` answers 503 for the affected model.

## 2. Production serving (optional)

The Flask development server is not meant for public deployment. A WSGI server works
unchanged, for example:

```bash
pip install gunicorn==23.0.0
gunicorn -w 2 -b 0.0.0.0:8000 app:app
```

Set `FLASK_SECRET_KEY` to a random value and keep `FLASK_DEBUG` unset.

## 3. Regenerate the saved outputs (optional, offline)

Only needed if the V4 outputs change. This step reads the V4 node table from `archive/`,
so the archive must be present. It uses its own environment:

```bash
python3 -m venv .venv-prepare
source .venv-prepare/bin/activate
pip install -r scripts/requirements-prepare.txt
python scripts/prepare_outputs.py
```

It writes `model/<key>/outputs/ranked_2023.csv`, `results/graph/data_summary.json` and
`results/comparison/priority_list_diagnostics.json`. It stops with an error, rather than
substituting data, if a source file is missing or if the conversion constants
(43.9922, 279.3358) disagree with the data. Re-running it on unchanged inputs gives
byte-identical files.

## 4. Regenerate the SVG illustrations (optional)

```bash
python3 scripts/build_svgs.py
```

Standard library only; deterministic. Restart the server afterwards, because inline SVGs
are cached in memory.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `ModuleNotFoundError: flask` | Activate the virtual environment and install `requirements.txt` |
| Yellow "missing result files" notice | A file under `model/` or `results/` was moved or deleted; restore it from `archive/` or the original V4 folder |
| `/api/run` returns 503 | `ranked_2023.csv` missing; run step 3 |
| Changes to SVGs or `web_data/*.json` not visible | Both are cached at start-up; restart the server |
