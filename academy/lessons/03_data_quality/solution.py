from collections import Counter


def check_dates(observed_dates, expected_dates):
    counts = Counter(observed_dates)
    return {"duplicates": sum(count - 1 for count in counts.values() if count > 1), "missing": sorted(set(expected_dates) - set(observed_dates))}
