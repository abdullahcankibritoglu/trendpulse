# Gate C report — Statistical Intelligence

**Status:** complete; awaiting Chief Architect review. No Trend Score, forecasting, API, or frontend work was started.

## Executive summary and implementation

The verified Silver Parquet now feeds reproducible EDA, historical-only rolling statistics, five anomaly approaches, hypothesis testing, and synthetic evaluation. `reference/trendpulse/statistics.py` implements the engine; `analytics_pipeline.py` writes seven Parquet outputs under `data/analytical/20241122_20261121_b2dbd7c55c69/` and mirrored DuckDB tables. The analytical grain is one topic/date with 21,900 unique rows and source inherited from Silver.

## Data quality and descriptive results

Raw hashes remained 30/30 valid. Analytical output has 21,900 rows, 30 topics, and the same 730-day UTC range. Mean topic views / median topic views / mean skewness by category were: films 6,649 / 5,567 / 3.23; games 4,412 / 3,855 / 7.80; technology 7,229 / 6,085 / 8.12. These high positive skews support robust/log summaries alongside means.

## Mathematical and temporal methodology

Formulations, window choices, edge cases, assumptions, and point-in-time rules are documented in [STATISTICAL_METHODOLOGY.md](STATISTICAL_METHODOLOGY.md). All rolling operational fields shift by one day before windowing. Undefined zero-MAD/zero-SD/zero-baseline values remain null, not zero scores. Retrospective ACF/PACF and correlations are clearly separated.

## Hypothesis and detector comparison

The within-week weekday/weekend permutation estimate was a log-attention effect of 0.0129 (95% bootstrap interval is persisted in `hypothesis_tests.parquet`), p=0.002 with 3,150 complete topic-week pairs. This is statistically detectable under the constrained permutation, but its practical magnitude is small and it is not population inference.

Synthetic results are explicitly artificial: Z, robust Z, percentile and seasonal detectors detected the injected intervals for all 30 topics; Isolation Forest did so for 29/30. Alerts outside injected intervals varied materially (Z 310, robust 575, seasonal 588, percentile 733, Isolation Forest 2,936), so no method is declared a winner. Details and limitations are in [ANOMALY_BENCHMARK.md](ANOMALY_BENCHMARK.md).

## Case studies

NVIDIA’s largest robust-Z observation is 2026-11-12 (366,417 views; robust Z 350.61); Minecraft’s is 2025-04-06 (37,408; 21.56); Interstellar’s is 2026-07-18 (50,275; 12.41). These are statistical departures relative to prior observations, not claims about external causes. GDELT/event context is unavailable.

## Commands, tests, and limitations

`python -m pytest -q` passed 14/14 after Gate C additions; Gate B regression had passed 11/11 before changes. The analysis command was `python -m trendpulse.analytics_pipeline --project-root .`. Tests cover prior-only baselines, future mutation invariance, warm-up, constant/zero-MAD behavior and reproducible synthetic injections, in addition to all Gate B checks.

Limitations: no real anomaly labels or GDELT data; selected topics are purposive; daily observations are autocorrelated; synthetic sensitivity is not real-world accuracy. The new Academy statistical-intelligence lab and EDA notebook are separate from production code.

## Acceptance status

- [x] All 30 topics analysed; raw hashes preserved.
- [x] Required detector families, point-in-time baselines and reproducible Parquet/DuckDB output implemented.
- [x] Real and synthetic evidence kept separate; no causal claims made.
- [x] Full implemented test suite passes.
- [x] Academy statistical-intelligence lab and visual EDA notebook added and reference validated.
