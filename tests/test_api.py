"""Contract checks against the actual, derived warehouse when present."""
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from trendpulse.api import create_app

ROOT=Path(__file__).resolve().parents[1]

def test_missing_publication_is_explicit(tmp_path):
    client=TestClient(create_app(tmp_path))
    response=client.get('/api/topics')
    assert response.status_code==503
    assert 'pipelines' in response.json()['detail']

def test_real_analytical_contract():
    if not (ROOT/'data/warehouse/trendpulse.duckdb').exists():
        pytest.skip('Derived warehouse has not been built')
    client=TestClient(create_app(ROOT))
    listing=client.get('/api/topics')
    assert listing.status_code==200
    assert listing.json()['count']==30
    topic_id=listing.json()['data'][0]['topic_id']
    daily=client.get('/api/topic',params={'topic_id':topic_id})
    assert daily.status_code==200
    assert len(daily.json()['data'])==730
    assert daily.json()['data'][0]['growth_7d_pct'] is None
    assert client.get('/api/forecasts',params={'topic_id':topic_id,'horizon':7}).json()['data']
    assert client.get('/api/reports',params={'topic_id':topic_id}).json()['data']['evidence']['source_sha256']
    assert client.get('/api/export/'+topic_id+'.csv').text.startswith('date_utc,views,')
    assert client.get('/api/topic',params={'topic_id':'does-not-exist'}).status_code==404
