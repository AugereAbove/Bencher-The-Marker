import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from bencher.core import evaluate
from bencher.report import build_report, sha256, write_report
from tests.factories import attempt_document, condition_document, dataset_document, encoded, inputs, key_document, response_document


class CommandTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        for name, factory in (("dataset", dataset_document), ("key", key_document), ("responses", response_document)):
            (self.root / f"{name}.json").write_bytes(encoded(factory()))

    def run_cli(self, report: str = "report.json", *extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([
            sys.executable, "-m", "bencher", "evaluate", "--dataset", str(self.root / "dataset.json"),
            "--key", str(self.root / "key.json"), "--responses", str(self.root / "responses.json"),
            "--report", str(self.root / report), *extra,
        ], capture_output=True, text=True, timeout=15)

    def test_end_to_end_and_stable_report(self) -> None:
        first = self.run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(self.run_cli("second.json").returncode, 0)
        data = (self.root / "report.json").read_bytes()
        self.assertEqual(data, (self.root / "second.json").read_bytes())
        report = json.loads(data)
        self.assertEqual(report["summary"]["macro_task_accuracy"], 0.5)
        self.assertFalse(report["identity_verified"])
        self.assertIsNone(report["summary"]["trials"][0]["interval"])
        self.assertEqual(report["provenance"]["dataset_sha256"], sha256((self.root / "dataset.json").read_bytes()))
        report_id = report.pop("report_id")
        canonical = json.dumps(report, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()
        self.assertEqual(report_id, sha256(canonical))

    def test_explicit_interval_assumption_is_recorded(self) -> None:
        self.assertEqual(self.run_cli("report.json", "--assume-independent-tasks").returncode, 0)
        report = json.loads((self.root / "report.json").read_bytes())
        self.assertTrue(report["assume_independent_tasks"])
        self.assertEqual(report["summary"]["trials"][0]["interval"]["method"], "wilson-score")

    def test_no_prompt_output_or_key_text_leaks(self) -> None:
        document = response_document()
        document["responses"][0]["output"] = "secret-response-\u001b[31m"
        (self.root / "responses.json").write_bytes(encoded(document))
        document = key_document()
        document["answers"][0]["accepted"] = ["secret-answer"]
        (self.root / "key.json").write_bytes(encoded(document))
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        text = (self.root / "report.json").read_text() + result.stdout + result.stderr
        for forbidden in ("secret-response", "secret-answer", "Translate cat", str(self.root)):
            self.assertNotIn(forbidden, text)

    def test_invalid_input_leaves_no_report_and_sanitizes_errors(self) -> None:
        (self.root / "responses.json").write_bytes(b'{"secret-token":"\x1b"}')
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / "report.json").exists())
        self.assertNotIn("secret-token", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unpaired_surrogate_fails_without_exposing_private_content(self) -> None:
        document = response_document()
        document["responses"][0]["output"] = "private-token-\ud800"
        (self.root / "responses.json").write_bytes(json.dumps(document, ensure_ascii=True).encode("ascii"))
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / "report.json").exists())
        for forbidden in ("private-token", "Traceback", str(self.root), "ud800"):
            self.assertNotIn(forbidden, result.stderr)

    def test_existing_report_and_input_are_not_overwritten(self) -> None:
        for destination in ("report.json", "responses.json"):
            path = self.root / destination
            if not path.exists():
                path.write_bytes(b"original")
            original = path.read_bytes()
            self.assertEqual(self.run_cli(destination).returncode, 2)
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(list(self.root.glob(".bencher-*")), [])

    def test_failed_publication_cleans_temporary_file(self) -> None:
        with patch("bencher.report.os.link", side_effect=OSError("sensitive path")):
            with self.assertRaises(OSError):
                write_report(self.root / "report.json", b"content")
        self.assertEqual(list(self.root.glob(".bencher-*")), [])
        self.assertFalse((self.root / "report.json").exists())

    def test_changed_inputs_change_report_identity(self) -> None:
        evaluation = evaluate(*inputs())
        key = encoded(key_document())
        first = build_report(evaluation, encoded(dataset_document()), key, encoded(response_document()))
        second = build_report(evaluation, encoded(dataset_document()), key + b"\n", encoded(response_document()))
        self.assertNotEqual(json.loads(first)["report_id"], json.loads(second)["report_id"])

    def test_optional_conditions_are_recorded_without_verifying_execution(self) -> None:
        path = self.root / "conditions.json"
        path.write_bytes(encoded(condition_document()))
        result = self.run_cli("report.json", "--conditions", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.root / "report.json").read_bytes())
        self.assertEqual(report["schema_version"], 2)
        self.assertEqual(report["condition_manifest"]["model_id"], "custom-model")
        self.assertFalse(report["conditions_verified"])
        self.assertNotIn(str(path), (self.root / "report.json").read_text())

    def test_malformed_and_mismatched_conditions_fail_before_publication(self) -> None:
        path = self.root / "conditions.json"
        for field in ("id", "system_id", "api_key"):
            document = condition_document()
            document[field] = "secret-value"
            path.write_bytes(encoded(document))
            result = self.run_cli("report.json", "--conditions", str(path))
            self.assertEqual(result.returncode, 2)
            self.assertFalse((self.root / "report.json").exists())
            self.assertNotIn("secret-value", result.stderr)
            self.assertNotIn(str(path), result.stderr)

    def test_failed_attempts_are_reported_without_hiding_denominators(self) -> None:
        (self.root / "responses.json").write_bytes(encoded(attempt_document()))
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.root / "report.json").read_bytes())
        self.assertEqual(report["schema_version"], 3)
        self.assertEqual(report["summary"]["macro_task_accuracy"], 0.25)
        self.assertEqual(report["attempt_summary"]["completed_count"], 1)
        self.assertEqual(report["attempt_summary"]["failed_count"], 3)

    def test_omitted_declared_trial_leaves_no_report(self) -> None:
        document = attempt_document()
        document["responses"] = document["responses"][:2]
        (self.root / "responses.json").write_bytes(encoded(document))
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / "report.json").exists())
