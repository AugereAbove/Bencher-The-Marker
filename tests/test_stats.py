import unittest

from bencher.core import evaluate
from bencher.protocol import parse_responses
from bencher.stats import summarize, wilson
from tests.factories import encoded, inputs, response_document


class StatisticsTests(unittest.TestCase):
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
