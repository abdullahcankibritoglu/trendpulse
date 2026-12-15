# TrendPulse

TrendPulse is a local-first trend-intelligence reference implementation and a separate educational workspace. It has completed **Gate B: Data Foundation** and is awaiting review before statistical modelling, machine learning, or frontend work begins.

The preserved historical Wikimedia collection is in [`TrendPulse_history`](TrendPulse_history).  It remains the immutable source snapshot for subsequent work.

Start with [GATE_B_REPORT.md](GATE_B_REPORT.md). Project governance and architecture are in:

- [PROJECT_SPEC.md](PROJECT_SPEC.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
- [DECISIONS.md](DECISIONS.md)
- [PROGRESS.md](PROGRESS.md)
- [EVALUATION_REPORT.md](EVALUATION_REPORT.md)

No claim in this repository equates Wikipedia attention with sales, demand, or commercial impact.

## Local setup and execution

Python 3.12 and `uv` are required. The project was tested with `uv 0.10.9` and CPython 3.12.10.

```powershell
$env:UV_CACHE_DIR = (Join-Path (Get-Location) '.uv-cache')
$env:UV_PYTHON_INSTALL_DIR = (Join-Path (Get-Location) '.uv-python')
uv venv --python C:\Path\To\Python312\python.exe .venv
uv lock
uv sync --all-groups
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m trendpulse.pipeline --project-root .
```

The pipeline reads immutable JSON under `TrendPulse_history/data/raw/` and creates ignored derived artifacts only under `data/processed/` and `data/warehouse/`. To collect a future Wikimedia snapshot, use a **new** `--raw-directory` with `python -m trendpulse.update`; never point it at the supplied historical snapshot.

Run Gate C’s derived statistical outputs with:

```powershell
.\.venv\Scripts\python.exe -m trendpulse.analytics_pipeline --project-root .
```

See [GATE_C_REPORT.md](GATE_C_REPORT.md), [STATISTICAL_METHODOLOGY.md](STATISTICAL_METHODOLOGY.md), and [ANOMALY_BENCHMARK.md](ANOMALY_BENCHMARK.md). These outputs describe public attention only; they do not establish causal events or commercial impact.
