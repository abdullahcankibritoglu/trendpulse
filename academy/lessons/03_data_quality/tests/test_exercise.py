import unittest
from exercise import check_dates


class QualityTests(unittest.TestCase):
    def test_missing_and_duplicates_are_separate(self):
        self.assertEqual(check_dates(["2024-01-01", "2024-01-01", "2024-01-03"], ["2024-01-01", "2024-01-02", "2024-01-03"]), {"duplicates": 1, "missing": ["2024-01-02"]})


if __name__ == "__main__":
    unittest.main()
