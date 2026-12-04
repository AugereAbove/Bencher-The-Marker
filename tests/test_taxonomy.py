import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bencher.protocol import ProtocolError, parse_dataset
from bencher.taxonomy import coverage, load_taxonomy, parse_registered_dataset
from tests.factories import dataset_document, encoded, inputs


class TaxonomyTests(unittest.TestCase):
    def test_hierarchy_and_minimum_families(self) -> None:
        taxonomy = load_taxonomy()
        families = {capability.id for capability in taxonomy.capabilities if "." not in capability.id}
        self.assertEqual(families, {"reasoning", "mathematics", "programming", "science", "knowledge", "learning", "language", "creativity", "context", "perception", "agency", "tools", "reliability", "efficiency"})

    def test_unknown_version_and_capability_fail_closed(self) -> None:
        for field, value in (("taxonomy_version", "future"), ("capability", "nonexistent")):
            document = dataset_document()
            if field == "capability":
                document["tasks"][0][field] = value
            else:
                document[field] = value
            with self.assertRaises(ProtocolError):
                parse_registered_dataset(encoded(document))

    def test_coverage_counts_parents_without_double_counting(self) -> None:
        report = coverage(inputs()[0])
        rows = {row["id"]: row for row in report["capabilities"]}
        self.assertEqual(rows["mathematics.arithmetic"]["direct_tasks"], 1)
        self.assertEqual(rows["mathematics"]["direct_tasks"], 0)
        self.assertEqual(rows["mathematics"]["subtree_tasks"], 1)
        self.assertEqual(rows["perception"]["subtree_tasks"], 0)
        self.assertFalse(report["validity_verified"])

    def test_parent_annotation_does_not_infer_child_coverage(self) -> None:
        document = dataset_document()
        document["tasks"][0]["capability"] = "mathematics"
        rows = {row["id"]: row for row in coverage(parse_dataset(encoded(document)))["capabilities"]}
        self.assertEqual(rows["mathematics"]["direct_tasks"], 1)
        self.assertEqual(rows["mathematics.arithmetic"]["subtree_tasks"], 0)

    def test_cli_writes_annotation_report_without_prompts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            destination = root / "coverage.json"
            dataset.write_bytes(encoded(dataset_document()))
            result = subprocess.run([sys.executable, "-m", "bencher", "coverage", "--dataset", str(dataset), "--report", str(destination)], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(destination.read_bytes())
            self.assertFalse(report["validity_verified"])
            self.assertNotIn("Translate cat", destination.read_text())
