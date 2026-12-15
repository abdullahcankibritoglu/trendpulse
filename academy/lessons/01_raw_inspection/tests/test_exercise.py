import unittest
from exercise import summarize_views


class RawInspectionTests(unittest.TestCase):
    def test_summary(self):
        self.assertEqual(summarize_views([{"views": 10}, {"views": 0}, {"views": 5}]), {"count": 3, "total": 15, "min": 0, "max": 10})

    def test_rejects_invalid_value(self):
        with self.assertRaises(ValueError):
            summarize_views([{"views": True}])


if __name__ == "__main__":
    unittest.main()
