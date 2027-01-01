from itertools import product
import math
import unittest

from bencher.stats import mcnemar_exact


class McNemarTests(unittest.TestCase):
    def test_hand_calculated_discordances(self) -> None:
        self.assertEqual(mcnemar_exact(1, 7), 18 / 256)
        self.assertEqual(mcnemar_exact(0, 10), 2 / 1024)
        self.assertEqual(mcnemar_exact(0, 0), 1)
        self.assertEqual(mcnemar_exact(5, 5), 1)
        self.assertEqual(mcnemar_exact(5, 6), 1)

    def test_matches_exhaustive_fair_direction_assignments(self) -> None:
        for total in range(13):
            head_counts = [sum(directions) for directions in product((False, True), repeat=total)]
            for left in range(total + 1):
                right = total - left
                extreme = sum(heads <= min(left, right) or heads >= max(left, right) for heads in head_counts)
                self.assertEqual(mcnemar_exact(left, right), extreme / len(head_counts))

    def test_symmetry_bounds_and_increasing_imbalance(self) -> None:
        for total in (10, 30, 100):
            previous = 0.0
            for left in range(total // 2 + 1):
                value = mcnemar_exact(left, total - left)
                self.assertEqual(value, mcnemar_exact(total - left, left))
                self.assertTrue(math.isfinite(value))
                self.assertLessEqual(previous, value)
                self.assertLessEqual(value, 1)
                previous = value

    def test_large_counts_do_not_overflow_and_underflow_is_explicit(self) -> None:
        self.assertEqual(mcnemar_exact(50000, 50000), 1)
        value = mcnemar_exact(49999, 50001)
        self.assertGreater(value, 0.99)
        self.assertLess(value, 1)
        self.assertEqual(mcnemar_exact(0, 100000), 0.0)
        self.assertGreater(mcnemar_exact(0, 1000), 0)

    def test_invalid_counts_are_rejected(self) -> None:
        for left, right in ((-1, 1), (1, -1), (True, 1), (0, False), (1.0, 1), (0, "1"), (None, 1), (math.nan, 1), (50001, 50000), (10 ** 1000, 0)):
            with self.assertRaises(ValueError):
                mcnemar_exact(left, right)
