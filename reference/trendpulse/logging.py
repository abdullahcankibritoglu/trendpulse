"""Small structured logging helper shared by source adapters and the pipeline."""
from __future__ import annotations

import json
import logging
from datetime import UTC, datetime


def event(logger: logging.Logger, name: str, **fields: object) -> None:
    logger.info(
        json.dumps(
            {"event": name, "timestamp_utc": datetime.now(UTC).isoformat(), **fields},
            sort_keys=True,
            default=str,
        )
    )
