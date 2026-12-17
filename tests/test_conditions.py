import json
import unittest

from bencher.conditions import parse_conditions
from bencher.core import evaluate
from bencher.protocol import ProtocolError
from bencher.report import build_report, sha256
from tests.factories import dataset_document, condition_document, encoded, inputs, key_document, response_document


class ConditionTests(unittest.TestCase):
    def test_records_separate_model_harness_permissions_and_budgets(self) -> None:
        manifest = parse_conditions(encoded(condition_document()))
        self.assertEqual(manifest.model_id, "custom-model")
        self.assertIsNone(manifest.model_revision)
        self.assertEqual(manifest.harness_revision, "1")
        self.assertEqual(manifest.tool_permissions, ("calculator", "read-files"))
        self.assertEqual(manifest.budgets.reasoning_tokens, 0)
        self.assertEqual(manifest.budgets.time_limit_ms, 30000)

    def test_unknown_budgets_and_no_tools_are_explicit(self) -> None:
        document = condition_document()
        document["budgets"] = dict.fromkeys(document["budgets"])
        document["tool_permissions"] = []
        manifest = parse_conditions(encoded(document))
        self.assertIsNone(manifest.budgets.context_tokens)
        self.assertIsNone(manifest.budgets.reasoning_tokens)
        self.assertEqual(manifest.tool_permissions, ())

    def test_schema_requires_every_field_and_rejects_extras(self) -> None:
        for field in condition_document():
            document = condition_document()
            del document[field]
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                parse_conditions(encoded(document))
        for field in ("extra", "api_key", "prompt"):
            document = condition_document()
            document[field] = "sensitive"
            with self.assertRaises(ProtocolError):
                parse_conditions(encoded(document))
        for version in (True, 1.0, "1", 2):
            document = condition_document()
            document["schema_version"] = version
            with self.assertRaises(ProtocolError):
                parse_conditions(encoded(document))

    def test_budgets_reject_invalid_values_and_unknown_fields(self) -> None:
        for field in condition_document()["budgets"]:
            for value in (True, -1, 1.5, "100", [], {}):
                document = condition_document()
                document["budgets"][field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ProtocolError):
                    parse_conditions(encoded(document))
            if field != "reasoning_tokens":
                document = condition_document()
                document["budgets"][field] = 0
                with self.assertRaises(ProtocolError):
                    parse_conditions(encoded(document))
            document = condition_document()
            del document["budgets"][field]
            with self.assertRaises(ProtocolError):
                parse_conditions(encoded(document))
        document = condition_document()
        document["budgets"]["extra"] = 1
        with self.assertRaises(ProtocolError):
            parse_conditions(encoded(document))

    def test_execution_locations_are_explicit(self) -> None:
        for location in ("local", "cloud", "hybrid", "unknown"):
            document = condition_document()
            document["execution_location"] = location
            self.assertEqual(parse_conditions(encoded(document)).execution_location, location)
        for location in ("Local", "", None, True, []):
            document = condition_document()
            document["execution_location"] = location
            with self.assertRaises(ProtocolError):
                parse_conditions(encoded(document))

    def test_permissions_are_unique_identifiers_and_canonicalized(self) -> None:
        for permissions in (["shell", "shell"], ["../secret"], [None], ["x"] * 100001, "shell", None):
            document = condition_document()
            document["tool_permissions"] = permissions
            with self.assertRaises(ProtocolError):
                parse_conditions(encoded(document))
        document = condition_document()
        document["tool_permissions"].reverse()
        self.assertEqual(parse_conditions(encoded(document)), parse_conditions(encoded(condition_document())))

    def test_component_labels_and_revisions_reject_unbounded_or_unsafe_text(self) -> None:
        for field in ("id", "system_id", "model_id", "model_revision", "harness_id", "harness_revision"):
            for value in ("x" * 129, "contains spaces", "../private", True):
                document = condition_document()
                document[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ProtocolError):
                    parse_conditions(encoded(document))

    def test_report_binds_manifest_to_system_and_condition(self) -> None:
        evaluation = evaluate(*inputs())
        for field in ("id", "system_id"):
            document = condition_document()
            document[field] = "mismatch"
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=encoded(document))

    def test_report_includes_unverified_declarations_and_content_hash(self) -> None:
        evaluation = evaluate(*inputs())
        data = encoded(condition_document())
        report = json.loads(build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=data))
        self.assertEqual(report["schema_version"], 2)
        self.assertEqual(report["condition_manifest"], condition_document())
        self.assertEqual(report["provenance"]["conditions_sha256"], sha256(data))
        self.assertFalse(report["conditions_verified"])
        self.assertFalse(report["identity_verified"])
        self.assertEqual(report["execution"], "saved-responses-only")
        self.assertEqual(build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=data), build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=data))

    def test_changed_budget_changes_report_identity_with_same_labels(self) -> None:
        evaluation = evaluate(*inputs())
        first = json.loads(build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=encoded(condition_document())))
        document = condition_document()
        document["budgets"]["context_tokens"] = 8192
        second = json.loads(build_report(evaluation, encoded(dataset_document()), encoded(key_document()), encoded(response_document()), condition_bytes=encoded(document)))
        self.assertEqual(first["condition_id"], second["condition_id"])
        self.assertNotEqual(first["report_id"], second["report_id"])
        self.assertEqual(first["scores"], second["scores"])

    def test_no_manifest_preserves_legacy_report_schema(self) -> None:
        report = json.loads(build_report(evaluate(*inputs()), encoded(dataset_document()), encoded(key_document()), encoded(response_document())))
        self.assertEqual(report["schema_version"], 1)
        self.assertNotIn("condition_manifest", report)
        self.assertNotIn("conditions_sha256", report["provenance"])
