# Evaluation report — Gate A

## Executed evidence checks

| Check | Actual result |
|---|---|
| File inventory | 30 final Wikipedia response files, each with response metadata and attempted-response evidence; one collection manifest and summary. |
| Raw row audit | 21,900 rows across 30 topics; all topics have 730 rows, 730 unique dates, `2024-11-22`–`2026-11-21`, no invalid or zero view rows. |
| Integrity audit | All 30 final `pageviews.json` SHA-256 digests match their `pageviews.meta.json`. |
| Category coverage | 10 technology, 10 games, 10 films. |
| GDELT inventory | Zero GDELT files in the historical package. |
| Notebook audit | Seven code cells. The final timestamp conversion records a `DateParseError` because no explicit format is supplied. |

## Existing test execution

`python -B -m unittest discover -s tests -v` and `py -3 -B -m unittest discover -s tests -v` could not start because neither launcher is on PATH. Invoking the Python 3.14 executable referenced by notebook output was denied by the execution sandbox. Therefore the two starter parser tests are **not executed**, not passed or failed. The history package contains no tests directory despite documentation referring to eight collection scenarios.

## Evaluation limitations

These are structural and integrity checks only. They do not validate article-title continuity, sample representativeness, causal explanations, detector quality, forecast accuracy, GDELT availability, or commercial impact.

## Gate B execution results

| Command | Exit code | Actual result |
|---|---:|---|
| `uv lock` | 0 | Resolved 15 packages. |
| `uv sync --all-groups` | 0 | Installed project, DuckDB 1.5.6, httpx 0.29.0 and pytest 8.4.2 in `.venv`. |
| `.venv\\Scripts\\python.exe -m pytest -q` | 0 | 11 passed in 1.28s on the final run. |
| Starter `unittest discover -s tests -v` through the configured uv project | 0 | 2 passed in 0.010s. |
| `.venv\\Scripts\\python.exe -m trendpulse.pipeline --project-root .` | 0 | Silver/Gold build: 21,900 valid rows, zero quarantined/duplicate/missing rows. |
| Same pipeline command a second time | 0 | Fact table remained 21,900 rows and 21,900 distinct fact keys. |
| Five temporary Academy workspaces with reference solutions | 0 | 7 lesson tests passed across the five workspaces. |

The original `python` and `py` launcher commands initially returned command-not-found. CPython 3.12.10 was present but sandbox execution needed the project-local uv-created environment. The resulting `.venv` executes successfully.

## Gate C execution results

Historical Gate C results below are superseded by release validation. On 2026-12-15, `.venv\\Scripts\\python.exe -m pytest -q` passed 32 tests with 17 non-fatal warnings. The corrected complete-week joint moving-block primary result was p≈.013 and log effect≈.01187 across 103 common weeks. The analytics pipeline processed 21,900 observations and evaluated 60 topic/horizon forecasts. Static export generated 122 JSON payloads. TypeScript checking and Vite production build passed. Local browser smoke checks covered all seven views, comparison, forecast, watchlist persistence, report, and health. No remote CI or public URL was verified.

Gate B regression passed 11/11 before implementation. After Gate C additions, `.venv\\Scripts\\python.exe -m pytest -q` passed 14/14 in 8.04s. The analysis pipeline created 21,900 statistical-intelligence rows covering all 30 topics and 730 dates; raw manifest verification remains 30 assets with zero hash mismatches.
