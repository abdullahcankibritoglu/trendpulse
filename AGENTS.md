# TrendPulse working agreement

## Current gate

Gate A is complete when its audit has been reviewed.  Do not begin major implementation until that approval is recorded in `DECISIONS.md`.

## Data safeguards

- Treat `TrendPulse_history/data/raw/**` as immutable evidence. Do not edit, move, delete, reformat, or deduplicate it.
- Read only each topic's final `pageviews.json` for analysis. Do not union `pageviews.attempt*.body` files with final responses.
- Do not claim that unavailable GDELT data, labels, or external events exist.
- Synthetic data is test-only, must be clearly marked, and must never be presented as observed trend data.

## Engineering safeguards

- Use temporal splits and fit every transformation only on the training window.
- Validate data before transformations; retain lineage, source version, and input hashes.
- Prefer deterministic, local-first commands. Keep secrets in environment variables and out of version control.
- After each milestone update `PROGRESS.md`, `DECISIONS.md`, and `EVALUATION_REPORT.md` with actual commands and results.

## Repository roles after Gate A

`reference/` will hold the production-oriented implementation; `academy/` will contain independent TODO-based exercises and their solutions. Neither directory has been created during Gate A.
