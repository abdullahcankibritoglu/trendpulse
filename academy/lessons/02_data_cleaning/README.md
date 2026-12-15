# Lesson 02 — UTC cleaning

**Concept:** The raw timestamp `YYYYMMDD00` denotes midnight in UTC. A date is an ordered calendar value, not an unvalidated display string.

**Manual exercise:** Convert `2024112200` to ISO date `2024-11-22`. Explain why `2024112201` must fail for daily data.

**Task:** Implement explicit timestamp parsing in `exercise.py`.

**Common mistakes:** Letting a library infer the format; applying a local timezone; accepting a non-midnight hour.

**Business interpretation:** Misdated observations can create false spikes around day boundaries.

**Interview prompt:** Why is UTC normalization essential before joining two daily data sources?

**Done when:** the lesson tests pass.
