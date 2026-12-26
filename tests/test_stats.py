from decimal import Decimal, localcontext
import math
import unittest

from bencher.core import evaluate
from bencher.protocol import parse_responses
from bencher.stats import summarize, wilson
from tests.factories import encoded, inputs, response_document


class StatisticsTests(unittest.TestCase):
    def test_extreme_confidence_agrees_with_independent_numerical_reference(self) -> None:
        for confidence in (0.95, 0.999999, math.nextafter(1.0, 0.0)):
            low, high = 0.0, 12.0
            for _ in range(100):
                midpoint = (low + high) / 2
                if math.erfc(midpoint / math.sqrt(2)) > 1 - confidence:
                    low = midpoint
                else:
                    high = midpoint
            with localcontext() as context:
                context.prec = 60
                squared = Decimal((low + high) / 2) ** 2
                for passes, total in ((0, 1), (1, 1), (1, 2), (3, 10), (0, 100000), (99999, 100000)):
                    count, size = Decimal(passes), Decimal(total)
                    root = (squared ** 2 + 4 * squared * count * (1 - count / size)).sqrt()
                    expected_lower = (2 * count + squared - root) / (2 * (size + squared))
                    expected_upper = (2 * count + squared + root) / (2 * (size + squared))
                    interval = wilson(passes, total, confidence)
                    with self.subTest(confidence=confidence, passes=passes, total=total):
                        self.assertAlmostEqual(interval.lower, float(expected_lower), places=14)
                        self.assertAlmostEqual(interval.upper, float(expected_upper), places=14)

    def test_representable_confidence_boundaries_remain_finite_and_ordered(self) -> None:
        for confidence in (math.nextafter(0.0, 1.0), 1e-10, 0.5, 0.99, math.nextafter(1.0, 0.0)):
            for passes in range(11):
                interval = wilson(passes, 10, confidence)
                self.assertTrue(math.isfinite(interval.lower))
                self.assertTrue(math.isfinite(interval.upper))
                self.assertLessEqual(0, interval.lower)
                self.assertLessEqual(interval.lower, interval.upper)
                self.assertLessEqual(interval.upper, 1)
                self.assertAlmostEqual(interval.lower, 1 - wilson(10 - passes, 10, confidence).upper, places=14)
            self.assertEqual(wilson(0, 10, confidence).lower, 0)
            self.assertEqual(wilson(10, 10, confidence).upper, 1)

    def test_published_wilson_reference(self) -> None:
        self.assertAlmostEqual(wilson(26, 200, 0.9).lower, 0.09577, places=5)
        interval = wilson(10, 100)
        self.assertAlmostEqual(interval.lower, 0.0552291370606751, places=12)
        self.assertAlmostEqual(interval.upper, 0.174365661504913, places=12)

    def test_boundaries_and_complement_symmetry(self) -> None:
        self.assertAlmostEqual(wilson(0, 10).lower, 0)
        self.assertAlmostEqual(wilson(10, 10).upper, 1)
        for total in (1, 2, 10, 100):
            for passes in range(total + 1):
                interval = wilson(passes, total)
                complement = wilson(total - passes, total)
                self.assertLessEqual(interval.lower, passes / total + 1e-14)
                self.assertGreaterEqual(interval.upper, passes / total - 1e-14)
                self.assertAlmostEqual(interval.lower, 1 - complement.upper)

    def test_invalid_inputs(self) -> None:
        for passes, total in ((0, 0), (-1, 5), (6, 5), (True, 1), (1, 1.5)):
            with self.assertRaises(ValueError):
                wilson(passes, total)
        for confidence in (0, 1, -1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                wilson(1, 2, confidence)

    def test_wider_confidence_produces_wider_interval(self) -> None:
        narrow, wide = wilson(4, 10, 0.9), wilson(4, 10, 0.99)
        self.assertLess(wide.lower, narrow.lower)
        self.assertGreater(wide.upper, narrow.upper)

    def test_intervals_require_explicit_assumption(self) -> None:
        evaluation = evaluate(*inputs())
        self.assertIsNone(summarize(evaluation).trials[0].interval)
        interval = summarize(evaluation, True).trials[0].interval
        self.assertIsNotNone(interval)
        self.assertIn("independent", interval.assumption)

    def test_repeated_trials_are_not_independent_task_instances(self) -> None:
        dataset, key, _ = inputs()
        document = response_document()
        document["responses"].extend([
            {"task_id": "a", "trial": 1, "output": "wrong"},
            {"task_id": "b", "trial": 1, "output": "chat"},
        ])
        evaluation = evaluate(dataset, key, parse_responses(encoded(document)))
        summary = summarize(evaluation, True)
        self.assertEqual((summary.task_count, summary.trial_count, summary.response_count), (2, 2, 4))
        self.assertEqual(summary.macro_task_accuracy, 0.5)
        self.assertEqual([task.accuracy for task in summary.tasks], [0.5, 0.5])
        for trial in summary.trials:
            self.assertEqual(trial.tasks, 2)
            self.assertEqual(trial.interval, wilson(1, 2))
