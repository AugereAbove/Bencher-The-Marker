from fractions import Fraction
from itertools import product
import math
import unittest

from bencher.stats import binary_brier_score


class BrierTests(unittest.TestCase):
    def test_reference_example_and_hand_calculation(self) -> None:
        self.assertAlmostEqual(binary_brier_score([0.1, 0.9, 0.8, 0.3], [False, True, True, False]), 0.0375)
        self.assertAlmostEqual(binary_brier_score([0.1, 0.8, 0.7], [False, True, False]), 0.18)

    def test_small_forecast_families_match_rational_reference(self) -> None:
        choices = (Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1))
        for forecasts in product(choices, repeat=3):
            for outcomes in product((False, True), repeat=3):
                reference = sum((forecast - int(outcome)) ** 2 for forecast, outcome in zip(forecasts, outcomes, strict=True)) / 3
                self.assertAlmostEqual(binary_brier_score([float(value) for value in forecasts], outcomes), float(reference), places=15)

    def test_perfect_inverted_and_uninformative_forecasts(self) -> None:
        outcomes = [False, True, True, False]
        self.assertEqual(binary_brier_score([0, 1, 1, 0], outcomes), 0)
        self.assertEqual(binary_brier_score([1, 0, 0, 1], outcomes), 1)
        self.assertEqual(binary_brier_score([0.5] * 4, outcomes), 0.25)

    def test_complement_order_and_input_preservation(self) -> None:
        probabilities = [0.2, 0.4, 0.9]
        outcomes = [False, True, True]
        score = binary_brier_score(probabilities, outcomes)
        self.assertAlmostEqual(score, binary_brier_score([1 - value for value in probabilities], [not value for value in outcomes]))
        self.assertEqual(score, binary_brier_score(probabilities[::-1], outcomes[::-1]))
        self.assertEqual(probabilities, [0.2, 0.4, 0.9])
        self.assertEqual(outcomes, [False, True, True])

    def test_invalid_inputs_are_not_silently_removed_or_coerced(self) -> None:
        for probabilities, outcomes in (([], []), ([0.5], []), ([], [True]), ([0.5], [True, False]), ([0.5] * 100001, [True] * 100001)):
            with self.assertRaises(ValueError):
                binary_brier_score(probabilities, outcomes)
        for probability in (True, False, None, "0.5", -0.01, 1.01, math.nan, math.inf, -math.inf, 10 ** 1000):
            with self.subTest(probability=probability), self.assertRaises(ValueError):
                binary_brier_score([probability], [True])
        for outcome in (0, 1, 0.0, 1.0, None, "true", math.nan):
            with self.subTest(outcome=outcome), self.assertRaises(ValueError):
                binary_brier_score([0.5], [outcome])
        self.assertEqual(binary_brier_score([0.5] * 100000, [True] * 100000), 0.25)

    def test_extreme_valid_probabilities_remain_bounded(self) -> None:
        for probability in (math.nextafter(0, 1), math.nextafter(1, 0)):
            for outcome in (True, False):
                score = binary_brier_score([probability], [outcome])
                self.assertTrue(math.isfinite(score))
                self.assertGreaterEqual(score, 0)
                self.assertLessEqual(score, 1)
