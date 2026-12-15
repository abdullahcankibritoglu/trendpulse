from datetime import date
import json
import logging
import httpx
import pytest
from trendpulse.wikimedia import collect_incremental_topic, retry_after_seconds
from trendpulse.gdelt import GdeltProvider


def test_restart_preserves_attempts_and_waits(tmp_path):
    now = [1000.0]
    sleeps = []
    def sleep(seconds):
        sleeps.append(seconds)
        now[0] += seconds
    kwargs = dict(raw_root=tmp_path/'raw', checkpoint_path=tmp_path/'checkpoint.json', topic={'id':'nvidia','wiki_article':'Nvidia'}, start=date(2026,1,1), end=date(2026,1,1), logger=logging.getLogger('test'), clock=lambda:now[0], sleep=sleep)
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(429,content=b'limited',headers={'Retry-After':'120'},request=r))) as client:
        collect_incremental_topic(client, **kwargs)
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={'items':[]},request=r))) as client:
        collect_incremental_topic(client, **kwargs)
    assert sleeps[-1] == 120
    assert (tmp_path/'raw/nvidia/pageviews.attempt1.body').read_bytes() == b'limited'
    assert (tmp_path/'raw/nvidia/pageviews.attempt2.body').exists()
    assert json.loads((tmp_path/'checkpoint.json').read_text())['next_allowed_at'] > now[0]


def test_retry_after_http_date():
    assert retry_after_seconds('Thu, 01 Jan 1970 00:02:00 GMT', 60) == 60
    assert retry_after_seconds('bad', 0) == 0


@pytest.mark.parametrize('payload', [{}, {'error':'rate limited'}, {'timeline':[]}, {'timeline':[{'series':'Volume Intensity','data':[{'date':'20260101T000000Z','value':-1}]}]}])
def test_gdelt_error_objects_never_available(tmp_path, payload):
    provider=GdeltProvider(tmp_path/'state.json',min_interval_seconds=0)
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,json=payload,request=r))) as client:
        status, result=provider.fetch_timeline(client,'Nvidia')
    assert status.status == 'unavailable' and result is None
