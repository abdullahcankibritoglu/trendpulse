"""Optional GDELT provider. Its unavailable state never blocks Wikimedia processing."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import time
from typing import Callable

import httpx


@dataclass(frozen=True)
class SourceStatus:
    source: str
    status: str
    checked_at_utc: str
    detail: str | None = None
    next_retry_at_utc: str | None = None


class GdeltProvider:
    """Conservative adapter with a persisted circuit breaker for an optional source."""

    def __init__(self, checkpoint: Path, min_interval_seconds: float = 15.0, failures_before_open: int = 2, sleep: Callable[[float], None] = time.sleep):
        self.checkpoint = checkpoint
        self.min_interval_seconds = min_interval_seconds
        self.failures_before_open = failures_before_open
        self.sleep = sleep

    def _read(self) -> dict:
        return json.loads(self.checkpoint.read_text(encoding="utf-8")) if self.checkpoint.exists() else {"failures": 0, "last_request_at": 0.0}

    def _write(self, state: dict) -> None:
        self.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        self.checkpoint.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")

    def fetch_timeline(self, client: httpx.Client, query: str) -> tuple[SourceStatus, dict | None]:
        state = self._read()
        now = time.time()
        open_until = float(state.get("open_until", 0))
        if now < open_until:
            return SourceStatus("gdelt", "circuit_open", datetime.now(UTC).isoformat(), "Previous GDELT failures opened the circuit", datetime.fromtimestamp(open_until, UTC).isoformat()), None
        self.sleep(max(0.0, float(state.get("last_request_at", 0)) + self.min_interval_seconds - now))
        try:
            response = client.get("https://api.gdeltproject.org/api/v2/doc/doc", params={"query": query, "mode": "timelinevol", "timespan": "30d", "format": "json"})
            state["last_request_at"] = time.time()
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", "60"))
                failures = int(state.get("failures", 0)) + 1
                state.update({"failures": failures, "open_until": time.time() + max(retry_after, 60 * 2 ** (failures - 1))})
                self._write(state)
                return SourceStatus("gdelt", "rate_limited", datetime.now(UTC).isoformat(), "HTTP 429", datetime.fromtimestamp(state["open_until"], UTC).isoformat()), None
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("GDELT response is not a JSON object")
        except (httpx.HTTPError, ValueError) as exc:
            failures = int(state.get("failures", 0)) + 1
            state.update({"failures": failures})
            if failures >= self.failures_before_open:
                state["open_until"] = time.time() + 60 * 2 ** (failures - self.failures_before_open)
            self._write(state)
            return SourceStatus("gdelt", "unavailable", datetime.now(UTC).isoformat(), str(exc), datetime.fromtimestamp(state["open_until"], UTC).isoformat() if state.get("open_until") else None), None
        state.update({"failures": 0, "open_until": 0})
        self._write(state)
        return SourceStatus("gdelt", "available", datetime.now(UTC).isoformat()), payload


def write_status(status: SourceStatus, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(asdict(status), indent=2), encoding="utf-8")
    return destination
