"""Append-only incremental Wikimedia collection with resumable checkpoints."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
import hashlib
import json
from pathlib import Path
import time
from urllib.parse import quote

import httpx

from .bronze import sha256_file
from .errors import SourceIntegrityError
from .logging import event

API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"


@dataclass(frozen=True)
class CollectionOutcome:
    topic_id: str
    status: str
    response_path: str | None
    detail: str | None = None


def _json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _checkpoint(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"completed_topics": []}


def collect_incremental_topic(
    client: httpx.Client,
    *,
    raw_root: Path,
    checkpoint_path: Path,
    topic: dict[str, str],
    start: date,
    end: date,
    logger,
    min_interval_seconds: float = 2.0,
    max_attempts: int = 3,
    sleep=time.sleep,
) -> CollectionOutcome:
    """Fetch one topic into a new snapshot path; existing final bytes are never replaced."""
    topic_id = topic["id"]
    folder = raw_root / topic_id
    final = folder / "pageviews.json"
    metadata = folder / "pageviews.meta.json"
    state = _checkpoint(checkpoint_path)
    if final.exists() or metadata.exists():
        if not (final.exists() and metadata.exists()):
            raise SourceIntegrityError(f"Partial raw asset for {topic_id}; refusing to overwrite it")
        recorded = json.loads(metadata.read_text(encoding="utf-8")).get("sha256")
        if recorded != sha256_file(final):
            raise SourceIntegrityError(f"Existing raw asset hash mismatch for {topic_id}")
        event(logger, "wikimedia_skip_existing", topic_id=topic_id, path=str(final))
        return CollectionOutcome(topic_id, "skipped_existing", str(final))

    folder.mkdir(parents=True, exist_ok=True)
    url = f"{API}/en.wikipedia.org/all-access/user/{quote(topic['wiki_article'], safe='')}/daily/{start:%Y%m%d}00/{end:%Y%m%d}00"
    delay = min_interval_seconds
    for attempt in range(1, max_attempts + 1):
        if attempt > 1:
            sleep(delay)
        requested_at = datetime.now(UTC).isoformat()
        try:
            response = client.get(url)
            body = response.content
            attempt_body = folder / f"pageviews.attempt{attempt}.body"
            attempt_body.write_bytes(body)
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = max(min_interval_seconds, float(retry_after))
                except (TypeError, ValueError):
                    delay = max(min_interval_seconds, delay * 2)
                _json(checkpoint_path, {**state, "topic_id": topic_id, "status": "rate_limited", "resume_after_seconds": delay})
                event(logger, "wikimedia_rate_limited", topic_id=topic_id, attempt=attempt, retry_after_seconds=delay)
                continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                raise ValueError("Wikimedia response lacks items array")
        except (httpx.HTTPError, ValueError) as exc:
            _json(checkpoint_path, {**state, "topic_id": topic_id, "status": "retrying", "attempt": attempt, "detail": str(exc)})
            event(logger, "wikimedia_request_failed", topic_id=topic_id, attempt=attempt, detail=str(exc))
            delay = max(min_interval_seconds, delay * 2)
            continue

        # The final response is created only after a valid response. No existing final can be replaced.
        final.write_bytes(body)
        meta = {
            "topic": topic,
            "request_url": url,
            "final_url": str(response.url),
            "requested_at_utc": requested_at,
            "status_code": response.status_code,
            "content_type": response.headers.get("content-type"),
            "sha256": hashlib.sha256(body).hexdigest(),
            "source": "wikimedia_pageviews",
            "start": str(start),
            "end": str(end),
        }
        _json(metadata, meta)
        completed = sorted(set(state.get("completed_topics", [])) | {topic_id})
        _json(checkpoint_path, {"completed_topics": completed, "last_topic_id": topic_id, "status": "ok"})
        event(logger, "wikimedia_collected", topic_id=topic_id, response_path=str(final), sha256=meta["sha256"])
        return CollectionOutcome(topic_id, "collected", str(final))
    return CollectionOutcome(topic_id, "failed", None, f"No successful response after {max_attempts} attempts")
