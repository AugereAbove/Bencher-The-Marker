from dataclasses import replace
import json
import unittest

from bencher.core import evaluate
from bencher.protocol import ProtocolError, parse_dataset, parse_key, parse_responses
from bencher.report import build_report, sha256
from tests.factories import attempt_document, dataset_document, encoded, inputs, key_document, response_document


class ReportProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.evaluation = evaluate(*inputs())
        self.dataset = encoded(dataset_document())
        self.key = encoded(key_document())
        self.responses = encoded(response_document())

    def test_rejects_changed_scores_and_identity(self) -> None:
        for forged in (
            replace(self.evaluation, system_id="other"),
            replace(self.evaluation, condition_id="other"),
            replace(self.evaluation, scores=()),
            replace(self.evaluation, scores=(replace(self.evaluation.scores[0], passed=False), *self.evaluation.scores[1:])),
        ):
            with self.subTest(forged=forged), self.assertRaises(ProtocolError):
                build_report(forged, self.dataset, self.key, self.responses)

    def test_rejects_unrelated_input_content_despite_matching_labels(self) -> None:
        dataset = dataset_document()
        dataset["tasks"][0]["prompt"] = "Different private prompt"
        key = key_document()
        key["answers"][0]["accepted"] = ["incorrect"]
        responses = response_document()
        responses["responses"][1]["output"] = "chat"
        for values in (
            (encoded(dataset), self.key, self.responses),
            (self.dataset, encoded(key), self.responses),
            (self.dataset, self.key, encoded(responses)),
        ):
            with self.subTest(values=values), self.assertRaises(ProtocolError):
                build_report(self.evaluation, *values)

    def test_rejects_invalid_bytes_for_each_hashed_input(self) -> None:
        for index in range(3):
            values = [self.dataset, self.key, self.responses]
            values[index] = b'{"private-token":NaN}'
            with self.subTest(index=index), self.assertRaises(ProtocolError):
                build_report(self.evaluation, *values)

    def test_rejects_unregistered_taxonomy(self) -> None:
        dataset = dataset_document()
        dataset["tasks"][0]["capability"] = "unregistered"
        data = encoded(dataset)
        evaluation = evaluate(parse_dataset(data), parse_key(self.key), parse_responses(self.responses))
        with self.assertRaises(ProtocolError):
            build_report(evaluation, data, self.key, self.responses)

    def test_attempt_status_and_plan_must_reproduce(self) -> None:
        responses = encoded(attempt_document())
        evaluation = evaluate(parse_dataset(self.dataset), parse_key(self.key), parse_responses(responses))
        for forged in (
            replace(evaluation, trial_ids=None),
            replace(evaluation, trial_ids=(0, 1, 2)),
            replace(evaluation, scores=tuple(replace(score, status="error") if score.status == "timeout" else score for score in evaluation.scores)),
        ):
            with self.subTest(forged=forged), self.assertRaises(ProtocolError):
                build_report(forged, self.dataset, self.key, responses)
        self.assertEqual(json.loads(build_report(evaluation, self.dataset, self.key, responses))["schema_version"], 3)

    def test_equivalent_serializations_hash_the_actual_supplied_bytes(self) -> None:
        document = response_document()
        document["responses"].reverse()
        responses = json.dumps(document, indent=4).encode()
        report = json.loads(build_report(self.evaluation, self.dataset, self.key, responses))
        self.assertEqual(report["provenance"]["responses_sha256"], sha256(responses))
        self.assertNotEqual(report["provenance"]["responses_sha256"], sha256(self.responses))
        self.assertEqual(report["summary"]["macro_task_accuracy"], 0.5)
