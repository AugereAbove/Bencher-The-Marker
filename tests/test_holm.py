from itertools import permutations, product
import math
import unittest

from bencher.stats import holm_adjust


def closed_bonferroni(values: tuple[float, ...]) -> tuple[float, ...]:
    adjusted = [0.0] * len(values)
    for mask in range(1, 1 << len(values)):
        members = [index for index in range(len(values)) if mask & (1 << index)]
        local = min(1.0, len(members) * min(values[index] for index in members))
        for index in members:
            adjusted[index] = max(adjusted[index], local)
    return tuple(adjusted)


class HolmTests(unittest.TestCase):
    def test_hand_calculated_family_and_original_order(self) -> None:
        values = [0.01, 0.04, 0.03, 0.002]
        result = holm_adjust(values)
        for actual, expected in zip(result, (0.03, 0.06, 0.06, 0.008), strict=True):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(values, [0.01, 0.04, 0.03, 0.002])

    def test_matches_closed_testing_reference_on_small_families(self) -> None:
        for size in range(1, 5):
            for values in product((0.0, 0.01, 0.03, 0.2, 0.9, 1.0), repeat=size):
                self.assertEqual(holm_adjust(values), closed_bonferroni(values))

    def test_ties_boundaries_and_permutation_equivariance(self) -> None:
        self.assertEqual(holm_adjust([0.01, 0.01, 0.01]), (0.03, 0.03, 0.03))
        self.assertEqual(holm_adjust([0, 1, 1]), (0, 1, 1))
        self.assertEqual(holm_adjust([0.25]), (0.25,))
        values = (0.001, 0.01, 0.04, 0.8)
        original = holm_adjust(values)
        for order in permutations(range(4)):
            self.assertEqual(holm_adjust(tuple(values[index] for index in order)), tuple(original[index] for index in order))
        tiny = math.nextafter(0.0, 1.0)
        self.assertEqual(holm_adjust([tiny, 1]), (2 * tiny, 1))

    def test_adjusted_values_are_bounded_and_do_not_reduce_raw_p_values(self) -> None:
        values = tuple(index / 1000 for index in range(1001))
        adjusted = holm_adjust(values)
        self.assertEqual(tuple(sorted(adjusted)), adjusted)
        for raw, corrected in zip(values, adjusted, strict=True):
            self.assertLessEqual(raw, corrected)
            self.assertLessEqual(corrected, 1)

    def test_invalid_families_fail_instead_of_dropping_tests(self) -> None:
        for values in ([], [0.1] * 100001, [True], [False], [None], ["0.1"], [-0.01], [1.01], [float("nan")], [float("inf")], [-float("inf")], [10 ** 1000]):
            with self.subTest(length=len(values)), self.assertRaises(ValueError):
                holm_adjust(values)
        self.assertEqual(len(holm_adjust([0.0] * 100000)), 100000)
