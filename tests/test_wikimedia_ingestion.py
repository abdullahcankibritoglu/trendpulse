from __future__ import annotations

from datetime import date
import json
import logging

import httpx

from trendpulse.wikimedia import collect_incremental_topic


def _logger():
    logger = logging.getLogger("test_wikimedia")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    return logger


def test_collection_is_idempotent_and_does_not_overwrite_raw(tmp_path):
    calls = 0
    def handler(request):
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"items": []}, request=request)
    client = httpx.Client(transport=httpx.MockTransport(handler))
    raw_root, checkpoint = tmp_path / "raw", tmp_path / "checkpoint.json"
    topic = {"id": "nvidia", "wiki_article": "Nvidia"}
    first = collect_incremental_topic(client, raw_root=raw_root, checkpoint_path=checkpoint, topic=topic, start=date(2026, 1, 1), end=date(2026, 1, 2), logger=_logger(), sleep=lambda _: None)
    saved = (raw_root / "nvidia" / "pageviews.json").read_bytes()
    second = collect_incremental_topic(client, raw_root=raw_root, checkpoint_path=checkpoint, topic=topic, start=date(2026, 1, 1), end=date(2026, 1, 2), logger=_logger(), sleep=lambda _: None)
    assert (first.status, second.status, calls) == ("collected", "skipped_existing", 1)
    assert (raw_root / "nvidia" / "pageviews.json").read_bytes() == saved
    assert "nvidia" in json.loads(checkpoint.read_text(encoding="utf-8"))["completed_topics"]


def test_rate_limit_persists_resume_checkpoint(tmp_path):
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(429, headers={"Retry-After": "2"}, request=request)))
    checkpoint = tmp_path / "checkpoint.json"
    outcome = collect_incremental_topic(client, raw_root=tmp_path / "raw", checkpoint_path=checkpoint, topic={"id": "nvidia", "wiki_article": "Nvidia"}, start=date(2026, 1, 1), end=date(2026, 1, 1), logger=_logger(), max_attempts=1, sleep=lambda _: None)
    state = json.loads(checkpoint.read_text(encoding="utf-8"))
    assert outcome.status == "failed"
    assert state["status"] == "rate_limited"
    assert state["resume_after_seconds"] >= 2
