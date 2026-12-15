# Operations runbook

Before refresh: verify raw immutability and manifest bounds. During refresh: respect persisted collector cooldowns and preserve attempt evidence. After refresh: run `pytest -q`, build Silver/Gold transactionally, validate publication pointer, and inspect missing-day quality rows. Roll back by repointing `current.json` to the last verified version.
