# Lesson 01 — Raw inspection

**Concept:** Before analysis, inspect the source shape and distinguish `items` from a row. The basic coverage calculation is `valid_rows / expected_rows`; it must not be inferred from a file merely existing.

**Manual exercise:** Given 3 rows with views `10, 0, 5`, calculate the total (15), minimum (0), maximum (10), and coverage when 4 rows were expected (75%).

**Task:** Implement `summarize_views` in `exercise.py` without modifying input data.

**Common mistakes:** Counting a metadata object as an observation; treating zero views as a missing record; ignoring an empty `items` list.

**Business interpretation:** A low count can be a valid observed signal; source completeness is a separate question.

**Interview prompt:** What checks would you perform before trusting an API time series?

**Done when:** `python -m unittest discover -s tests -v` passes.
