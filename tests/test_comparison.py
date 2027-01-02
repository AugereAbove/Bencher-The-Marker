from dataclasses import asdict, replace
import json
import unittest

from bencher.comparison import paired_summary
from bencher.core import evaluate
from bencher.protocol import ProtocolError, parse_responses
from tests.factories import attempt_document, encoded, inputs


class ComparisonTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataset, self.key, _ = inputs()
        self.left = evaluate(self.dataset, self.key, parse_responses(encoded(attempt_document())))
        document = attempt_document()
        document["system_id"] = "right"
        document["responses"][0]["output"] = "wrong"
        document["responses"][1].update(status="ok", output="chat")
        document["responses"][2].update(status="ok", output="4")
        self.right = evaluate(self.dataset, self.key, parse_responses(encoded(document)))

    def test_paired_counts_and_task_delta_retain_failures(self) -> None:
        summary = paired_summary(self.left, self.right)
        self.assertEqual((summary.both_pass, summary.left_only, summary.right_only, summary.both_fail), (0, 1, 2, 1))
        self.assertEqual((summary.task_count, summary.paired_attempt_count), (2, 4))
        self.assertEqual((summary.left_failed_attempts, summary.right_failed_attempts), (3, 1))
        self.assertEqual(summary.macro_task_accuracy_delta, -0.25)
        self.assertEqual([(task.task_id, task.trials, task.accuracy_delta) for task in summary.tasks], [("a", 2, 0), ("b", 2, -0.5)])
        self.assertFalse(summary.conditions_verified)
        self.assertFalse(summary.identities_verified)
        self.assertFalse(summary.grading_verified)
        self.assertNotIn("prompt", json.dumps(asdict(summary)))

    def test_swapping_systems_reverses_delta_and_discordances(self) -> None:
        forward, reverse = paired_summary(self.left, self.right), paired_summary(self.right, self.left)
        self.assertEqual(forward.left_only, reverse.right_only)
        self.assertEqual(forward.right_only, reverse.left_only)
        self.assertEqual(forward.macro_task_accuracy_delta, -reverse.macro_task_accuracy_delta)
        self.assertEqual(paired_summary(self.left, self.left).macro_task_accuracy_delta, 0)

    def test_score_order_does_not_change_pairing(self) -> None:
        self.assertEqual(paired_summary(self.left, self.right), paired_summary(replace(self.left, scores=self.left.scores[::-1]), self.right))

    def test_mismatched_declarations_are_rejected(self) -> None:
        changed_dataset = replace(self.dataset, tasks=(replace(self.dataset.tasks[0], prompt="changed"), self.dataset.tasks[1]))
        for right in (
            replace(self.right, dataset=changed_dataset),
            replace(self.right, condition_id="other"),
            replace(self.right, trial_ids=None),
        ):
            with self.assertRaises(ProtocolError):
                paired_summary(self.left, right)

    def test_missing_duplicate_unbalanced_and_empty_pairs_fail(self) -> None:
        for scores in ((), self.right.scores[:-1], self.right.scores + (self.right.scores[0],), self.right.scores[:2]):
            with self.subTest(scores=scores), self.assertRaises(ProtocolError):
                paired_summary(self.left, replace(self.right, scores=scores))
        changed = tuple(replace(score, trial=score.trial + 2) for score in self.right.scores)
        with self.assertRaises(ProtocolError):
            paired_summary(self.left, replace(self.right, scores=changed))

    def test_legacy_evaluations_can_be_paired(self) -> None:
        evaluation = evaluate(*inputs())
        summary = paired_summary(evaluation, evaluation)
        self.assertEqual((summary.both_pass, summary.both_fail, summary.paired_attempt_count), (1, 1, 2))
