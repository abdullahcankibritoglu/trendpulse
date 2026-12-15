"""Append-only incremental Wikimedia collection with resumable checkpoints."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
import hashlib
import json
from pathlib import Path
import time
import math
import re
from uuid import uuid4
from email.utils import parsedate_to_datetime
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
    temporary = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    temporary.replace(path)


def _checkpoint(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"completed_topics": []}


def retry_after_seconds(value, now: float) -> float:
    try:
        seconds = float(value)
        return max(0.0, seconds) if math.isfinite(seconds) else 0.0
    except (TypeError, ValueError):
        try:
            moment = parsedate_to_datetime(value)
            return max(0.0, moment.replace(tzinfo=moment.tzinfo or UTC).timestamp() - now)
        except (TypeError, ValueError, OverflowError):
            return 0.0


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
    clock=time.time,
) -> CollectionOutcome:
    """Fetch one topic into a new snapshot path; existing final bytes are never replaced."""
    topic_id = topic["id"]
    if not re.fullmatch(r"[a-z0-9_]+", topic_id):
        raise ValueError("Unsafe topic ID")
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
    attempts = [int(m.group(1)) for p in folder.glob('pageviews.attempt*.*') if (m := re.match(r'pageviews\.attempt(\d+)\.', p.name))]
    offset = max(attempts, default=0)
    for retry in range(max_attempts):
        attempt = offset + retry + 1
        sleep(max(0.0, float(state.get('next_allowed_at', 0)) - clock()))
        requested_at = datetime.now(UTC).isoformat()
        state['next_allowed_at'] = clock() + min_interval_seconds
        _json(checkpoint_path, state)
        try:
            response = client.get(url)
            body = response.content
            attempt_body = folder / f"pageviews.attempt{attempt}.body"
            with attempt_body.open('xb') as stream:
                stream.write(body)
            with (folder / f'pageviews.attempt{attempt}.meta.json').open('x', encoding='utf-8') as stream:
                json.dump({'request_url':url, 'requested_at_utc':requested_at, 'status_code':response.status_code, 'retry_after':response.headers.get('Retry-After'), 'sha256':hashlib.sha256(body).hexdigest()}, stream)
            state['next_allowed_at'] = clock() + min_interval_seconds
            if response.status_code == 429:
                failures = int(state.get('failures', 0)) + 1
                delay = max(min_interval_seconds, retry_after_seconds(response.headers.get('Retry-After'), clock()), min(1800, 60 * 2 ** min(failures-1, 5)))
                state.update(failures=failures, next_allowed_at=clock()+delay, topic_id=topic_id, status='rate_limited', resume_after_seconds=delay)
                _json(checkpoint_path, state)
                event(logger, "wikimedia_rate_limited", topic_id=topic_id, attempt=attempt, retry_after_seconds=delay)
                break
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                raise ValueError("Wikimedia response lacks items array")
        except (httpx.HTTPError, ValueError) as exc:
            state.update(topic_id=topic_id, status='retrying', attempt=attempt, detail=str(exc), next_allowed_at=clock()+min(1800, 30*2**min(retry,5)))
            _json(checkpoint_path, state)
            event(logger, "wikimedia_request_failed", topic_id=topic_id, attempt=attempt, detail=str(exc))
            continue

        # The final response is created only after a valid response. No existing final can be replaced.
        with final.open('xb') as stream:
            stream.write(body)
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
        _json(checkpoint_path, {"completed_topics": completed, "last_topic_id": topic_id, "status": "ok", "next_allowed_at":state['next_allowed_at'], "failures":0})
        event(logger, "wikimedia_collected", topic_id=topic_id, response_path=str(final), sha256=meta["sha256"])
        return CollectionOutcome(topic_id, "collected", str(final))
    return CollectionOutcome(topic_id, "failed", None, f"No successful response after {max_attempts} attempts")
