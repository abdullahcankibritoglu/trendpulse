# Gate A audit report

**Status:** submitted for Chief Architect review — no major implementation begun.

## Scope and evidence

The audit inspected the current `TrendPulse_history` package and the supplied `trendpulse_starter` directory. The historical package contains the raw Wikipedia collector, topic catalog, one notebook, documentation, and one 730-day raw snapshot. The starter contains a standard-library feasibility script, a three-topic catalog, and two parser unit tests.

The raw manifest and summary claim 30 topics × 730 days. Direct inspection confirms 30 final JSON responses, 21,900 rows, 730 unique UTC days per topic (`2024-11-22` through `2026-11-21`), no duplicate/out-of-range/invalid or zero view rows, and all 30 response hashes matching their metadata. Category balance is 10 technology, 10 games, and 10 films. This verifies structural completeness, not semantic correctness or representativeness.

The notebook is a small NVIDIA data-understanding exploration, not an EDA or detection pipeline. Its final code cell has an executed `DateParseError`: the raw `YYYYMMDD00` timestamp needs explicit parsing. Neither rolling statistics nor anomaly/event analysis exists in the supplied notebook.

The historical collector is a useful Wikimedia-only foundation: it serializes requests, saves attempt metadata and raw bytes, paces requests, persists cooldown state after 429, validates payload structure, and prevents simultaneous collectors. Its test scenarios are asserted only in `COLLECTION_NOTES.md`; no corresponding test files were supplied. GDELT exists only in the starter feasibility prototype, which retries generically but lacks durable per-request metadata, checkpoints/resume, rate-limit-specific backoff, and historical responses. No GDELT data is present, so no news feature or documented-event result is available.

## Gap assessment

| Area | Gate A finding | Status |
|---|---|---|
| Raw Wikipedia ingestion | Historical snapshot and a resumable collector exist. | Partial foundation |
| GDELT ingestion | Feasibility-only three-topic script; no retained data. | Missing |
| Validation and lineage | Wikipedia structural checks and hashes exist; no unified data contracts or pipeline lineage. | Partial |
| SQL/model | No database, schema, migrations, or analytical queries. | Missing |
| Analysis | No consolidated EDA, robust statistics, hypothesis tests, or multiple-testing policy. | Missing |
| Detection/features/score | No reusable implementations or transparent comparison. | Missing |
| Forecasting/ML | No targets, baselines, backtests, or reports. | Missing |
| API/frontend/watchlist | No FastAPI, React/TypeScript application, or persistence. | Missing |
| Academy | No independent lessons or validation tooling. | Missing |
| CI/governance | No CI; Gate A governance documents now establish a baseline. | Partial |

## Acceptance criteria for implementation

1. A reproducible command builds a DuckDB database from unchanged raw snapshots and records input hashes, counts, and run version.
2. Validation rejects or flags malformed timestamps, duplicate topic-days, invalid views, unexpected dimensions, and source coverage gaps without mutating raw data.
3. Wikimedia and GDELT collectors persist attempts, source metadata, exponential rate-limit state, checkpoints, and resumable outcomes; unavailable source data is surfaced as unavailable.
4. Schema and documented SQL expose topics, dates, attention, news coverage, lineage, feature, event, and forecast relations with appropriate indexes/physical ordering.
5. EDA reports distributions, seasonality, missingness, cross-topic scaling limitations, and stated statistical assumptions.
6. Z-score, robust Z-score, percentile, Isolation Forest, strict, gap-tolerant, and hysteresis outputs are reproducible and compared without invented labels or accuracy scores.
7. Trend Score ranks relative abnormality/momentum rather than raw scale alone; weights, sensitivity, and limitations are versioned.
8. Forecast experiments include naive and seasonal-naive baselines, temporal splits, walk-forward folds, leakage checks, error analysis, and only justified model complexity.
9. FastAPI serves persisted results and availability metadata; the four React pages display no invented calculations, and watchlists persist locally or in the approved local store.
10. Academy has roughly 20 independently solvable lessons, each with explanation, manual exercise, TODO task, automated validation, solution, common mistakes, business interpretation, interview questions, and completion criteria.
11. Unit/integration tests and CI execute deterministically; documentation records executed commands and actual results.

## Delivery roadmap (after approval)

| Milestone | Deliverables | Exit evidence |
|---|---|---|
| B. Foundation | Project layout, environment, contracts, raw-to-staging validator, DuckDB schema, CI | Rebuildable database and passing validation tests |
| C. Sources | Incremental Wikimedia/GDELT adapters, retry/checkpoint/lineage, graceful degradation | Fixture and resume/rate-limit integration tests |
| D. Analysis | EDA, SQL, robust statistics, feature store, documented assumptions | Reproducible analysis report with no causal overclaim |
| E. Detection | Seven detector/event approaches, parameter registry, comparison artifacts | Method coverage and transparent non-label-based comparison |
| F. Forecasting | Targets, baselines, classical/tree experiments, backtests, explainability | Held-out/walk-forward error report and leakage tests |
| G. Product | FastAPI, React pages, persistent watchlist, accessibility/responsiveness | API/UI integration tests against pipeline artifacts |
| H. Academy | ~20 isolated lessons, workspace generator, validator, solutions | Each lesson passes its own completion validation |

## Risks and recommended decisions

- The topic list is purposive and chosen after the historical period began; conclusions cannot generalize to all topics or establish ex-ante discovery performance.
- Single exact English Wikipedia titles may break around page moves, redirects, ambiguity, or semantic drift. Preserve the original measure and flag continuity investigations instead of silently merging it.
- 730 daily points per topic is modest for complex/deep models. Baselines and simpler models should be the default; deep learning requires evidence of incremental value.
- GDELT has known rate-limit instability. The product must operate accurately with it absent and label event/news fields unavailable.
- Wikipedia views are a public-attention proxy, not individual reach, demand, sales, or causation.

**Gate decision:** the verified Wikipedia snapshot is suitable to begin foundation work after review. Gate B must first make parsing and validation reproducible, retain raw provenance, and establish tests before analytics or UI implementation.
