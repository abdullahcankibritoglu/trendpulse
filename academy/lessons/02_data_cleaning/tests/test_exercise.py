import unittest
from exercise import to_utc_date


class CleaningTests(unittest.TestCase):
    def test_explicit_format(self):
        self.assertEqual(to_utc_date("2024112200"), "2024-11-22")

    def test_rejects_non_midnight(self):
        with self.assertRaises(ValueError):
            to_utc_date("2024112201")


if __name__ == "__main__":
    unittest.main()
