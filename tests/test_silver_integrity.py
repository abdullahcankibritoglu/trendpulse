import pytest
from conftest import row, write_snapshot
from trendpulse.bronze import discover_snapshot
from trendpulse.errors import DataQualityError
from trendpulse.silver import transform_snapshot

@pytest.mark.parametrize('records', [
    [row(), row('2024112300')],
    [row(article='Different_article')],
])
def test_rejects_extra_dates_and_wrong_mapping(tmp_path, records):
    snapshot = discover_snapshot(write_snapshot(tmp_path / 'raw', {'nvidia': records}))
    with pytest.raises(DataQualityError):
        transform_snapshot(snapshot)
