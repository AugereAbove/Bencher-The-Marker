import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from bencher.forge import encode_document, generate_state_machine, verify_generated, write_generated
from bencher.protocol import MAX_INPUT_BYTES, ProtocolError
from bencher.report import sha256


class ForgeVerificationTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name) / "generated"
        self.benchmark = generate_state_machine(42, 3, 5)
        write_generated(self.directory, self.benchmark)

    def test_verification_is_read_only(self) -> None:
        original = {path.name: path.read_bytes() for path in self.directory.iterdir()}
        verify_generated(self.directory)
        self.assertEqual(original, {path.name: path.read_bytes() for path in self.directory.iterdir()})

    def test_manifest_serialization_can_vary_but_generated_bytes_cannot(self) -> None:
        manifest = self.directory / "manifest.json"
        manifest.write_text(json.dumps(json.loads(self.benchmark.manifest)), encoding="utf-8")
        verify_generated(self.directory)
        for name in ("dataset.json", "key.json"):
            path = self.directory / name
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            with self.subTest(name=name), self.assertRaises(ProtocolError):
                verify_generated(self.directory)
            path.write_bytes(original)

    def test_rejects_modified_metadata_types_and_unknown_fields(self) -> None:
        for field, value in (
            ("schema_version", True), ("schema_version", 2), ("schema_version", 1.0),
            ("generator", "future"), ("seed", True), ("seed", "42"), ("seed", -1),
            ("task_count", 1001), ("task_count", 0), ("steps", 65), ("steps", None),
            ("benchmark_validity_verified", 0), ("benchmark_validity_verified", True),
            ("unique_prompt_count", 0), ("state_count", 5), ("action_count", 3),
            ("ground_truth_check", "other"), ("dataset_sha256", "0" * 64),
            ("answer_key_sha256", "0" * 64), ("extra", "private-token"),
        ):
            manifest = json.loads(self.benchmark.manifest)
            manifest[field] = value
            (self.directory / "manifest.json").write_bytes(encode_document(manifest))
            with self.subTest(field=field, value=value), self.assertRaises(ProtocolError):
                verify_generated(self.directory)
        for field in json.loads(self.benchmark.manifest):
            manifest = json.loads(self.benchmark.manifest)
            del manifest[field]
            (self.directory / "manifest.json").write_bytes(encode_document(manifest))
            with self.subTest(missing=field), self.assertRaises(ProtocolError):
                verify_generated(self.directory)

    def test_rejects_malformed_and_duplicate_manifest_fields(self) -> None:
        for data in (b"[]", b"not json", b'{"seed":42,"seed":43}', b'{"seed":NaN}', b'{"seed":"\\ud800"}'):
            (self.directory / "manifest.json").write_bytes(data)
            with self.subTest(data=data), self.assertRaises(ProtocolError):
                verify_generated(self.directory)

    def test_rejects_forged_hashes_for_modified_answers(self) -> None:
        key = json.loads(self.benchmark.key)
        key["answers"][0]["accepted"] = ["incorrect"]
        key_bytes = encode_document(key)
        (self.directory / "key.json").write_bytes(key_bytes)
        manifest = json.loads(self.benchmark.manifest)
        manifest["answer_key_sha256"] = sha256(key_bytes)
        (self.directory / "manifest.json").write_bytes(encode_document(manifest))
        with self.assertRaises(ProtocolError):
            verify_generated(self.directory)
        (self.directory / "manifest.json").write_bytes(self.benchmark.manifest)
        with self.assertRaises(ProtocolError):
            verify_generated(self.directory)

    def test_missing_files_and_each_file_byte_limit_fail(self) -> None:
        for name in ("dataset.json", "key.json", "manifest.json"):
            path = self.directory / name
            original = path.read_bytes()
            path.unlink()
            with self.subTest(missing=name), self.assertRaises(OSError):
                verify_generated(self.directory)
            path.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
            with self.subTest(oversized=name), self.assertRaises(ProtocolError):
                verify_generated(self.directory)
            path.write_bytes(original)

    def test_unsupported_version_and_invalid_parameter_types_do_not_regenerate(self) -> None:
        for field, value in (("generator", "future"), ("task_count", True)):
            manifest = json.loads(self.benchmark.manifest)
            manifest[field] = value
            (self.directory / "manifest.json").write_bytes(encode_document(manifest))
            with patch("bencher.forge.generate_state_machine") as generate:
                with self.assertRaises(ProtocolError):
                    verify_generated(self.directory)
                generate.assert_not_called()

    def test_cli_returns_sanitized_status_without_publishing(self) -> None:
        command = [sys.executable, "-B", "-m", "bencher", "verify", "forge", "--directory", str(self.directory)]
        success = subprocess.run(command, capture_output=True, text=True, timeout=15)
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertEqual(success.stdout.strip(), "verification complete")
        (self.directory / "manifest.json").write_bytes(b'{"private-token":NaN}')
        failed = subprocess.run(command, capture_output=True, text=True, timeout=15)
        self.assertEqual(failed.returncode, 2)
        for forbidden in ("private-token", "Traceback", str(self.directory)):
            self.assertNotIn(forbidden, failed.stdout + failed.stderr)
        self.assertEqual({path.name for path in self.directory.iterdir()}, {"dataset.json", "key.json", "manifest.json"})
