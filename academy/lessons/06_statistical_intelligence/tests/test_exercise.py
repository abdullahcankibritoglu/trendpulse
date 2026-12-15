import unittest
from exercise import prior_mean, interest


class StatisticalLabTests(unittest.TestCase):
    def test_strictly_prior_window(self):
        self.assertEqual(prior_mean([10, 12, 11, 13, 26], 4), [None, None, None, None, 11.5])

    def test_zero_denominator_is_undefined(self):
        self.assertIsNone(interest(20, 0))
        self.assertEqual(interest(20, 10), 2)
