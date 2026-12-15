# Local API

Run `\.venv\Scripts\python.exe -m trendpulse.api` from the repository root after publishing the warehouse. `GET /health` returns service status. `GET /api/topics` returns the verified topic summary. `GET /api/topic?topic_id=nvidia` returns the latest product-metric rows. Responses identify limitations; no endpoint fabricates GDELT or event context.
