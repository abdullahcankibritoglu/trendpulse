# Gate B report — Data Foundation

**Status:** complete and submitted for Chief Architect review. Statistical modelling, machine learning, API, and frontend work have not begun.

## 1. Executive summary

Gate B establishes a reproducible local Wikimedia data foundation. The immutable 30-topic raw snapshot was verified before and after the implementation. It now produces a typed Silver Parquet dataset, a quality report, and an idempotently loaded Gold DuckDB warehouse. The actual historical build produced 21,900 valid observations with no detected missing topic-days, duplicates, negative values, or quarantined records. GDELT is implemented as optional resilience infrastructure only; no unavailable data was fabricated or represented as zero.

## 2. Implementation details

- **Bronze:** `reference/trendpulse/bronze.py` discovers final raw response files, parses metadata, validates SHA-256 checksums, and writes a derived source manifest. `wikimedia.py` provides append-only incremental collection with attempt bodies, checkpoint/resume state, `Retry-After` handling, exponential backoff and structured JSON logging events. `gdelt.py` persists a conservative rate-limit/circuit-breaker state and returns availability status instead of breaking the pipeline.
- **Silver:** `silver.py` parses `YYYYMMDD00` strictly as UTC, enforces Wikimedia dimensions and non-negative integer counts, detects duplicates/missing dates, quarantines bad records, rejects invalid snapshots, emits a quality report, and writes ZSTD Parquet in a bulk operation.
- **Gold:** `sql/01_schema.sql` creates `dim_topic`, `dim_date`, `fact_pageviews`, optional `fact_media_coverage`, `ingestion_runs`, and `data_quality_results`; fact grain is `(topic_id, date_utc, source_snapshot_id)`. `sql/02_analytical_views.sql` supplies coverage, ranking, and `LAG`/`LEAD` views. Gold loading is idempotent at the fact key.
- **Notebook:** the original NVIDIA notebook is unchanged. [02_nvidia_timestamp_corrected.ipynb](notebooks/02_nvidia_timestamp_corrected.ipynb) separately uses `%Y%m%d%H` and verifies 730 UTC observations.

## 3. Changed files

- Packaging/environment: `pyproject.toml`, `uv.lock`, `.gitignore`, `.github/workflows/test.yml`.
- Foundation: `reference/trendpulse/{bronze,silver,warehouse,wikimedia,gdelt,update,logging,errors,pipeline}.py`.
- SQL: `sql/01_schema.sql`, `sql/02_analytical_views.sql`, `sql/03_example_queries.sql`.
- Tests: `tests/` (11 behavioral tests).
- Education: `academy/` with five independent Gate B lessons and workspace generator.
- Governance: `README.md`, `ARCHITECTURE.md`, `DATA_DICTIONARY.md`, `DECISIONS.md`, `PROGRESS.md`, `EVALUATION_REPORT.md`, and this report.

Generated outputs are deliberately untracked: `data/processed/silver/20241122_20261121_b2dbd7c55c69/pageviews.parquet`, its quality/source manifests, and `data/warehouse/trendpulse.duckdb`.

## 4. Environment setup

The environment issue was diagnosed first. `python` and `py` were not resolvable in the command environment although CPython 3.12.10 and `uv 0.10.9` were installed. A direct system interpreter could not be used under the sandbox; `uv` successfully created project-local `.venv` from CPython 3.12.10. Future setup is documented in `README.md`:

```powershell
$env:UV_CACHE_DIR = (Join-Path (Get-Location) '.uv-cache')
$env:UV_PYTHON_INSTALL_DIR = (Join-Path (Get-Location) '.uv-python')
uv venv --python C:\Path\To\Python312\python.exe .venv
uv lock
uv sync --all-groups
```

## 5. Exact executed commands

| Command | Exit | Output summary |
|---|---:|---|
| `uv venv --python C:\Users\abdul\AppData\Local\Programs\Python\Python312\python.exe .venv` | 0 | Created `.venv` using CPython 3.12.10. |
| `uv lock` | 0 | Resolved 15 packages. |
| `uv sync --all-groups` | 0 | Installed 15 packages. |
| `.\.venv\Scripts\python.exe -m pytest -q` | 0 | `11 passed in 1.28s`. |
| `uv run --project <project-root> python -B -m unittest discover -s tests -v` in `trendpulse_starter` | 0 | Supplied parser tests: 2 passed. |
| `.\.venv\Scripts\python.exe -u -m trendpulse.pipeline --project-root .` | 0 | Built Silver/Gold artifacts and reported all 21,900 valid rows. |
| Same pipeline command again plus read-only DuckDB checks | 0 | 21,900 fact rows and 21,900 distinct fact keys; no rerun duplicates. |
| Corrected-notebook cell executed from JSON | 0 | `730 NVIDIA observations: 2024-11-22 to 2026-11-21 (UTC)`. |

The initial bare `python`/`py` commands exited 1 because those commands were not available to the shell. They were not treated as test results.

## 6. Actual test results

The 11 passing project tests cover explicit timestamp parsing, corrupt checksums, source lineage, negative values, duplicate dates, missing dates, invalid dimensions, idempotent raw collection, rate-limit checkpoints, optional GDELT circuit opening, Gold primary-key enforcement, and `LAG` SQL correctness. The supplied starter parser suite also passed 2/2. Five generated Academy workspaces passed their reference-solution tests (7 tests total).

## 7. Data-quality metrics

| Metric | Actual value |
|---|---:|
| Expected / received topics | 30 / 30 |
| Expected / valid rows | 21,900 / 21,900 |
| Quarantined rows | 0 |
| Duplicate topic-date keys | 0 |
| Missing topic-date keys | 0 |
| Date range | 2024-11-22 through 2026-11-21 UTC |
| Raw assets / hash mismatches after build | 30 / 0 |
| Gold facts / distinct fact keys after second run | 21,900 / 21,900 |

## 8. Database schema

`dim_topic` stores catalog identity; `dim_date` stores UTC date attributes; `fact_pageviews` holds each observed topic-day and raw hash. `fact_media_coverage` is empty because no GDELT observations were supplied; a missing row means unavailable, never zero. `ingestion_runs` identifies derived pipeline runs, while `data_quality_results` stores validation evidence. Topic/date and date indexes support range and per-topic access. Full keys, grain, relationships, and lineage are documented in `DATA_DICTIONARY.md`.

## 9. Sample SQL outputs

The real run returned `vw_topic_coverage = (30 topics, min 730 days, max 730 days)`. The first three NVIDIA rows from `vw_pageview_daily_changes` were:

| UTC date | Views | Previous day | Change |
|---|---:|---:|---:|
| 2024-11-22 | 10,992 | NULL | NULL |
| 2024-11-23 | 8,608 | 10,992 | -2,384 |
| 2024-11-24 | 7,784 | 8,608 | -824 |

`fact_media_coverage` has 0 rows. The left-join query in `sql/03_example_queries.sql` therefore exposes media coverage as unavailable (`NULL`/false), not zero.

## 10. Known limitations

- GDELT live ingestion was not attempted because no source access was required for Gate B and the source is optional; its resilience behavior is tested with clearly synthetic HTTP fixtures.
- The historical checks are structural. They do not settle Wikipedia title continuity, selection bias, semantic drift, causality, or purchase intent.
- Incremental collection code is unit-tested with mocked HTTP but has not been run against the live Wikimedia API during this gate.
- The supplied `trendpulse_starter` remains outside this workspace; its two tests ran successfully, but it is not part of the repository CI workflow.
- DuckDB creates an ingestion-run record for every successful rebuild; facts are idempotent, while run history intentionally is not.

## 11. Educational materials created

`academy/` contains independently generated workspaces for: raw data inspection, UTC cleaning, data quality validation, relational modelling, and SQL window functions. Each includes a manual exercise, a TODO implementation, a test, a separate reference solution, common mistakes, business meaning, interview prompt, and completion criterion. `academy/academy.py init` omits solutions from learner workspaces; `validate` executes only that workspace’s tests.

## 12. Gate B acceptance checklist

- [x] Reproducible Python 3.12 environment works.
- [x] Existing and new tests execute successfully.
- [x] Original raw files remained unchanged (30/30 hashes match).
- [x] Historical data passes required integrity metrics.
- [x] Verified Silver Parquet contains all historical records.
- [x] DuckDB queries all 21,900 facts.
- [x] A rerun creates no duplicate fact keys.
- [x] Separate corrected NVIDIA notebook executes successfully.
- [x] GDELT absence does not break Wikimedia processing and remains explicit.
- [x] Quality reports and source manifests are reproducible.
- [x] Setup and execution instructions are documented.

## 13. Recommended next steps

Seek Chief Architect approval for Gate C. The next gate should begin with reproducible EDA and descriptive SQL on the existing Gold facts, document assumptions and multiple-testing considerations, and only then implement statistical detection methods. Do not begin forecasting, ML, FastAPI, or React until the approved Gate C scope authorizes them.
