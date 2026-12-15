import pytest
from trendpulse.publication import publish_snapshot, resolve_snapshot

def test_failed_validation_and_corruption_preserve_last_good(tmp_path):
    source = tmp_path/'source.json'
    source.write_text('{"real":1}')
    root = tmp_path/'snapshots'
    first = publish_snapshot(root, {'data.json':source}, lambda _: None)
    def reject(_):
        raise ValueError('quality failed')
    with pytest.raises(ValueError):
        publish_snapshot(root, {'data.json':source}, reject)
    assert resolve_snapshot(root).name == first
    second = publish_snapshot(root, {'data.json':source}, lambda _: None)
    (root/second/'data.json').write_text('corrupted')
    assert resolve_snapshot(root).name == first
