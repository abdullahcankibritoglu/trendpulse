import sqlite3
import unittest
from exercise import daily_change_sql


class WindowTests(unittest.TestCase):
    def test_lag_and_difference(self):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE fact_pageviews (topic_id TEXT, date_utc TEXT, views INTEGER)")
        db.executemany("INSERT INTO fact_pageviews VALUES (?, ?, ?)", [("nvidia", "2024-01-01", 10), ("nvidia", "2024-01-02", 14)])
        rows = db.execute(daily_change_sql()).fetchall()
        self.assertEqual(rows, [("nvidia", "2024-01-01", 10, None, None), ("nvidia", "2024-01-02", 14, 10, 4)])


if __name__ == "__main__":
    unittest.main()
