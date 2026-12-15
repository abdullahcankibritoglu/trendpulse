from datetime import datetime


def to_utc_date(timestamp):
    if not isinstance(timestamp, str):
        raise ValueError("timestamp must be a string")
    value = datetime.strptime(timestamp, "%Y%m%d%H")
    if value.hour != 0:
        raise ValueError("expected UTC midnight")
    return value.date().isoformat()
