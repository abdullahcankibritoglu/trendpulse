# Anomaly benchmark — Gate C

No verified real-world anomaly labels exist. Real-data outputs therefore report detection frequency/agreement only and must not be read as accuracy, precision, recall, or F1.

The synthetic benchmark copies each topic, freezes a 365-day calibration period, then deterministically injects one 4× spike and one 14-day 2× sustained shift into the remaining days (seed `20261129`). Original data is never changed. Reported fields are detection rate across topics, first alert delay relative to the first injected day, and alerts outside injected periods during evaluation.

This measures sensitivity to these particular artificial patterns, not performance on real events. Detector configuration is fixed before injected evaluation; no result is used to retune thresholds.
