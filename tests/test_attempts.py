import json
import unittest

from bencher.core import evaluate
from bencher.protocol import ProtocolError, parse_key, parse_responses
from bencher.report import build_report
from bencher.stats import summarize, summarize_attempts, wilson
from tests.factories import dataset_document, attempt_document, condition_document, encoded, inputs, key_document, response_document


class AttemptTests(unittest.TestCase):
    def evaluation(self, document: dict):
        dataset, key, _ = inputs()
        return evaluate(dataset, key, parse_responses(encoded(document)))

    def test_failed_attempts_stay_in_task_and_trial_denominators(self) -> None:
        evaluation = self.evaluation(attempt_document())
        summary = summarize(evaluation, True)
        self.assertEqual((summary.task_count, summary.trial_count, summary.response_count), (2, 2, 4))
        self.assertEqual(summary.macro_task_accuracy, 0.25)
        self.assertEqual([task.accuracy for task in summary.tasks], [0.5, 0.0])
        self.assertEqual(summary.trials[0].interval, wilson(1, 2))
        self.assertEqual(summary.trials[1].interval, wilson(0, 2))
        self.assertEqual([score.passed for score in evaluation.scores], [True, False, False, False])

    def test_completion_and_completed_accuracy_are_separate(self) -> None:
        summary = summarize_attempts(self.evaluation(attempt_document()))
        self.assertEqual((summary.attempt_count, summary.completed_count, summary.failed_count), (4, 1, 3))
        self.assertEqual(summary.completion_rate, 0.25)
        self.assertEqual(summary.completed_response_accuracy, 1.0)
        self.assertEqual(summary.status_counts, {"ok": 1, "error": 1, "timeout": 1, "cancelled": 1})

    def test_incorrect_completed_response_is_not_an_execution_failure(self) -> None:
        document = attempt_document()
        document["responses"][1].update(status="ok", output="incorrect")
        evaluation = self.evaluation(document)
        summary = summarize_attempts(evaluation)
        self.assertEqual(summary.completed_count, 2)
        self.assertEqual(summary.failed_count, 2)
        self.assertEqual(summary.completion_rate, 0.5)
        self.assertEqual(summary.completed_response_accuracy, 0.5)
        self.assertEqual(summarize(evaluation).macro_task_accuracy, 0.25)

    def test_all_failures_have_zero_pass_rate_and_undefined_completed_accuracy(self) -> None:
        document = attempt_document()
        document["responses"][0].update(status="timeout", output=None)
        evaluation = self.evaluation(document)
        self.assertEqual(summarize(evaluation).macro_task_accuracy, 0.0)
        summary = summarize_attempts(evaluation)
        self.assertEqual(summary.failed_count, 4)
        self.assertEqual(summary.completion_rate, 0.0)
        self.assertIsNone(summary.completed_response_accuracy)

    def test_failed_attempt_cannot_match_an_accepted_empty_string(self) -> None:
        document = key_document()
        for answer in document["answers"]:
            answer["accepted"] = [""]
        attempts = attempt_document()
        attempts["responses"][0]["output"] = ""
        dataset = inputs()[0]
        evaluation = evaluate(dataset, parse_key(encoded(document)), parse_responses(encoded(attempts)))
        self.assertEqual(sum(score.passed for score in evaluation.scores), 1)
        self.assertTrue(evaluation.scores[0].passed)
        self.assertTrue(all(not score.passed for score in evaluation.scores if score.status != "ok"))

    def test_omitting_an_entire_declared_trial_is_rejected(self) -> None:
        document = attempt_document()
        document["responses"] = [response for response in document["responses"] if response["trial"] == 0]
        with self.assertRaises(ProtocolError):
            self.evaluation(document)

    def test_missing_and_undeclared_attempts_are_rejected(self) -> None:
        for mutation in ("missing", "extra-trial", "unknown-task", "duplicate"):
            document = attempt_document()
            if mutation == "missing":
                document["responses"].pop()
            elif mutation == "extra-trial":
                document["responses"][0]["trial"] = 2
            elif mutation == "unknown-task":
                document["responses"][0]["task_id"] = "unknown"
            else:
                document["responses"].append(document["responses"][0])
            with self.subTest(mutation=mutation), self.assertRaises(ProtocolError):
                self.evaluation(document)

    def test_trial_plan_requires_unique_nonnegative_integers(self) -> None:
        for trial_ids in ([], None, "0", [0, 0], [True], [-1], [1.0], ["0"], [0] * 100001):
            document = attempt_document()
            document["trial_ids"] = trial_ids
            with self.subTest(plan_type=type(trial_ids).__name__), self.assertRaises(ProtocolError):
                parse_responses(encoded(document))

    def test_declared_trials_can_be_noncontiguous_and_ordered_arbitrarily(self) -> None:
        document = attempt_document()
        document["trial_ids"] = [9, 4]
        for response in document["responses"]:
            response["trial"] = 4 if response["trial"] == 0 else 9
        first = self.evaluation(document)
        self.assertEqual(first.trial_ids, (4, 9))
        document["responses"].reverse()
        document["trial_ids"].reverse()
        self.assertEqual(first, self.evaluation(document))

    def test_status_and_output_combinations_are_strict(self) -> None:
        for status in ("unknown", "OK", "", None, True, []):
            document = attempt_document()
            document["responses"][0]["status"] = status
            with self.subTest(status=status), self.assertRaises(ProtocolError):
                parse_responses(encoded(document))
        for status in ("error", "timeout", "cancelled"):
            for output in ("", "private error text", 4, False):
                document = attempt_document()
                document["responses"][0].update(status=status, output=output)
                with self.subTest(status=status, output=output), self.assertRaises(ProtocolError):
                    parse_responses(encoded(document))
        for output in (None, 4, False):
            document = attempt_document()
            document["responses"][0]["output"] = output
            with self.assertRaises(ProtocolError):
                parse_responses(encoded(document))

    def test_schema_fields_cannot_be_mixed_or_omitted(self) -> None:
        for field in ("trial_ids", "schema_version", "responses"):
            document = attempt_document()
            del document[field]
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                parse_responses(encoded(document))
        for field in ("status", "output"):
            document = attempt_document()
            del document["responses"][0][field]
            with self.assertRaises(ProtocolError):
                parse_responses(encoded(document))
        document = response_document()
        document["responses"][0]["status"] = "ok"
        with self.assertRaises(ProtocolError):
            parse_responses(encoded(document))
        document = attempt_document()
        document["responses"][0]["error_message"] = "private error text"
        with self.assertRaises(ProtocolError):
            parse_responses(encoded(document))

    def test_schema_three_report_preserves_plan_and_failure_provenance(self) -> None:
        document = attempt_document()
        evaluation = self.evaluation(document)
        report_bytes = build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(document))
        report = json.loads(report_bytes)
        self.assertEqual(report["schema_version"], 3)
        self.assertEqual(report["response_schema_version"], 2)
        self.assertEqual(report["trial_ids"], [0, 1])
        self.assertEqual(report["primary_metric"], "completion-adjusted-pass-rate")
        self.assertEqual(report["attempt_summary"]["failed_count"], 3)
        self.assertEqual({score["status"] for score in report["scores"]}, {"ok", "error", "timeout", "cancelled"})
        with_conditions = json.loads(build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(document), condition_bytes=encoded(condition_document())))
        self.assertEqual(with_conditions["schema_version"], 3)
        self.assertIn("condition_manifest", with_conditions)
        self.assertFalse(with_conditions["conditions_verified"])

    def test_legacy_reports_retain_their_score_fields_and_schema_versions(self) -> None:
        evaluation = evaluate(*inputs())
        for conditions, expected_version in ((None, 1), (encoded(condition_document()), 2)):
            report = json.loads(build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=conditions))
            self.assertEqual(report["schema_version"], expected_version)
            self.assertEqual(set(report["scores"][0]), {"task_id", "capability", "trial", "passed"})
            self.assertNotIn("attempt_summary", report)
            self.assertNotIn("trial_ids", report)
