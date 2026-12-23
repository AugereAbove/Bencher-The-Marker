import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bencher.meta import audit_dataset
from bencher.protocol import MAX_INPUT_BYTES, ProtocolError
from bencher.report import sha256
from tests.factories import dataset_document, encoded


def dataset_with_prompts(prompts: list[str]) -> dict:
    document = dataset_document()
    document["tasks"] = [
        {"id": f"task-{index}", "prompt": prompt, "capability": "reasoning.deductive"}
        for index, prompt in enumerate(prompts)
    ]
    return document


class MetaTests(unittest.TestCase):
    def test_exact_duplicates_are_grouped_without_exposing_text(self) -> None:
        document = dataset_with_prompts(["private-one", "private-two", "private-one", "private-one", "private-two", "unique"])
        document["tasks"][2]["capability"] = "mathematics"
        data = encoded(document)
        report_bytes = audit_dataset(data)
        report = json.loads(report_bytes)
        self.assertEqual(report["duplicate_prompt_groups"], [["task-0", "task-2", "task-3"], ["task-1", "task-4"]])
        self.assertEqual(report["task_count"], 6)
        self.assertEqual(report["unique_prompt_count"], 3)
        self.assertEqual(report["duplicate_group_count"], 2)
        self.assertEqual(report["tasks_in_duplicate_groups"], 5)
        self.assertEqual(report["excess_duplicate_tasks"], 3)
        self.assertEqual(report["dataset_sha256"], sha256(data))
        self.assertFalse(report["sampling_independence_verified"])
        self.assertFalse(report["benchmark_validity_verified"])
        self.assertNotIn(b"private", report_bytes)
        self.assertEqual(report_bytes, audit_dataset(data))

    def test_unique_and_single_task_datasets_do_not_imply_validity(self) -> None:
        for prompts in (["one"], ["one", "two"]):
            report = json.loads(audit_dataset(encoded(dataset_with_prompts(prompts))))
            self.assertEqual(report["unique_prompt_count"], len(prompts))
            self.assertEqual(report["duplicate_prompt_groups"], [])
            for field in ("duplicate_group_count", "tasks_in_duplicate_groups", "excess_duplicate_tasks"):
                self.assertEqual(report[field], 0)
            self.assertFalse(report["benchmark_validity_verified"])

    def test_comparison_does_not_normalize_text(self) -> None:
        prompts = ["Text", "text", "Text ", " Text", "Text\n", "Téxt", "Te\u0301xt"]
        report = json.loads(audit_dataset(encoded(dataset_with_prompts(prompts))))
        self.assertEqual(report["unique_prompt_count"], len(prompts))
        document = dataset_with_prompts(["é", "é"])
        self.assertEqual(json.loads(audit_dataset(json.dumps(document, ensure_ascii=True).encode()))["unique_prompt_count"], 1)

    def test_groups_are_stable_across_task_order_and_hashes_bind_original_bytes(self) -> None:
        document = dataset_with_prompts(["repeat", "repeat", "other"])
        first = json.loads(audit_dataset(encoded(document)))
        document["tasks"].reverse()
        second = json.loads(audit_dataset(encoded(document)))
        self.assertEqual(first["duplicate_prompt_groups"], second["duplicate_prompt_groups"])
        self.assertNotEqual(first["dataset_sha256"], second["dataset_sha256"])

    def test_rejects_malformed_oversized_and_unregistered_inputs(self) -> None:
        for data in (b"not json", b'{}', b" " * (MAX_INPUT_BYTES + 1)):
            with self.assertRaises(ProtocolError):
                audit_dataset(data)
        for field, value in (("taxonomy_version", "future"), ("schema_version", True)):
            document = dataset_document()
            document[field] = value
            with self.assertRaises(ProtocolError):
                audit_dataset(encoded(document))

    def test_cli_writes_new_report_and_sanitizes_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            dataset = root / "dataset.json"
            report = root / "audit.json"
            data = encoded(dataset_with_prompts(["private-prompt", "private-prompt"]))
            dataset.write_bytes(data)
            command = [sys.executable, "-B", "-m", "bencher", "audit", "--dataset", str(dataset), "--report", str(report)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            original = report.read_bytes()
            self.assertEqual(json.loads(original)["duplicate_group_count"], 1)
            self.assertNotIn(b"private-prompt", original)
            self.assertEqual(dataset.read_bytes(), data)
            self.assertEqual(subprocess.run(command, capture_output=True, timeout=15).returncode, 2)
            self.assertEqual(report.read_bytes(), original)
            report.unlink()
            dataset.write_bytes(b'{"private-token":NaN}')
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(report.exists())
            for text in ("private-token", "Traceback", str(root)):
                self.assertNotIn(text, result.stdout + result.stderr)
