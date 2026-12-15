from __future__ import annotations

import httpx

from trendpulse.gdelt import GdeltProvider


def test_optional_gdelt_rate_limit_opens_circuit_without_raising(tmp_path):
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(429, headers={"Retry-After": "1"}, request=request)))
    provider = GdeltProvider(tmp_path / "gdelt.json", min_interval_seconds=0, sleep=lambda _: None)
    status, payload = provider.fetch_timeline(client, "NVIDIA")
    assert payload is None
    assert status.status == "rate_limited"
    status, payload = provider.fetch_timeline(client, "NVIDIA")
    assert payload is None
    assert status.status == "circuit_open"
