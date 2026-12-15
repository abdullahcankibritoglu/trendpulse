import unittest
from exercise import fact_pageviews_sql


class ModelingTests(unittest.TestCase):
    def test_grain_and_constraints_are_declared(self):
        sql = " ".join(fact_pageviews_sql().lower().split())
        self.assertIn("primary key (topic_id, date_utc, source_snapshot_id)", sql)
        self.assertIn("check (views >= 0)", sql)


if __name__ == "__main__":
    unittest.main()
