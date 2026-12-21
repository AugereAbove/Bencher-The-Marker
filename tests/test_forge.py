import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from bencher.core import evaluate
from bencher.forge import generate_state_machine, write_generated
from bencher.protocol import ProtocolError, parse_key, parse_responses
from bencher.report import sha256, write_report
from bencher.taxonomy import parse_registered_dataset
from tests.factories import encoded


def solve_rendered_prompt(prompt: str) -> str:
    transitions = {
        state: {"a": left, "b": right}
        for state, left, right in re.findall(r"^(s[0-3]): a -> (s[0-3]), b -> (s[0-3])$", prompt, re.MULTILINE)
    }
    start = re.search(r"^Start: (s[0-3])$", prompt, re.MULTILINE).group(1)
    actions = re.search(r"^Actions: ([ab ]+)$", prompt, re.MULTILINE).group(1).split()
    candidates = []
    for final in transitions:
        reachable = {final}
        for action in reversed(actions):
            reachable = {state for state, targets in transitions.items() if targets[action] in reachable}
        if start in reachable:
            candidates.append(final)
    if len(candidates) != 1:
        raise AssertionError("rendered machine must have one final state")
    return candidates[0]


class ForgeTests(unittest.TestCase):
    def test_pinned_small_machine(self) -> None:
        generated = generate_state_machine(0, 1, 3)
        prompt = json.loads(generated.dataset)["tasks"][0]["prompt"]
        self.assertIn("s0: a -> s3, b -> s2", prompt)
        self.assertIn("s2: a -> s0, b -> s3", prompt)
        self.assertIn("s3: a -> s2, b -> s2", prompt)
        self.assertIn("Start: s3\nActions: a b b", prompt)
        self.assertEqual(parse_key(generated.key).answers[0].accepted, ("s2",))
        self.assertEqual(solve_rendered_prompt(prompt), "s2")

    def test_reference_answers_match_backward_solver_on_rendered_prompts(self) -> None:
        for seed in range(50):
            for steps in (1, 12, 64):
                generated = generate_state_machine(seed, 10, steps)
                dataset = parse_registered_dataset(generated.dataset)
                key = parse_key(generated.key)
                self.assertEqual(len(dataset.tasks), 10)
                for task, answer in zip(dataset.tasks, key.answers, strict=True):
                    self.assertEqual(answer.task_id, task.id)
                    self.assertEqual(answer.accepted, (solve_rendered_prompt(task.prompt),))

    def test_reproducibility_and_manifest_hashes(self) -> None:
        first = generate_state_machine(123, 5, 8)
        self.assertEqual(first, generate_state_machine(123, 5, 8))
        self.assertNotEqual(first.dataset, generate_state_machine(124, 5, 8).dataset)
        manifest = json.loads(first.manifest)
        self.assertEqual(manifest["dataset_sha256"], sha256(first.dataset))
        self.assertEqual(manifest["answer_key_sha256"], sha256(first.key))
        self.assertFalse(manifest["benchmark_validity_verified"])
        self.assertEqual(manifest["unique_prompt_count"], len({task["prompt"] for task in json.loads(first.dataset)["tasks"]}))
        for token in (b'"accepted"', b'"answers"', b'"seed"', b'"ground_truth_check"'):
            self.assertNotIn(token, first.dataset)

    def test_parameter_bounds_and_boolean_rejection(self) -> None:
        for kwargs in (
            {"seed": -1}, {"seed": 2 ** 64}, {"seed": True},
            {"task_count": 0}, {"task_count": 1001}, {"task_count": True},
            {"steps": 0}, {"steps": 65}, {"steps": True},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ProtocolError):
                generate_state_machine(**({"seed": 0} | kwargs))
        self.assertEqual(len(parse_registered_dataset(generate_state_machine(2 ** 64 - 1, 1000, 64).dataset).tasks), 1000)

    def test_generated_answers_score_and_distractors_fail(self) -> None:
        generated = generate_state_machine(42, 8, 6)
        dataset = parse_registered_dataset(generated.dataset)
        key = parse_key(generated.key)
        responses = {
            "schema_version": 1, "dataset_id": dataset.id, "dataset_version": dataset.version,
            "system_id": "fixture", "condition_id": "unverified", "responses": [
                {"task_id": answer.task_id, "trial": 0, "output": answer.accepted[0]} for answer in key.answers
            ],
        }
        self.assertTrue(all(score.passed for score in evaluate(dataset, key, parse_responses(encoded(responses))).scores))
        for record in responses["responses"]:
            record["output"] = "s" + str((int(record["output"][1]) + 1) % 4)
        self.assertFalse(any(score.passed for score in evaluate(dataset, key, parse_responses(encoded(responses))).scores))

    def test_writer_refuses_existing_directory_and_leaves_incomplete_failure_visible(self) -> None:
        generated = generate_state_machine(0)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "generated"
            write_generated(directory, generated)
            original = {path.name: path.read_bytes() for path in directory.iterdir()}
            with self.assertRaises(FileExistsError):
                write_generated(directory, generate_state_machine(1))
            self.assertEqual(original, {path.name: path.read_bytes() for path in directory.iterdir()})
            failed = Path(temporary) / "failed"
            with patch("bencher.forge.write_report", side_effect=OSError("private-path")), self.assertRaises(OSError):
                write_generated(failed, generated)
            self.assertFalse((failed / "manifest.json").exists())
            partial = Path(temporary) / "partial"

            def fail_key(path: Path, data: bytes) -> None:
                if path.name == "key.json":
                    raise OSError("private-path")
                write_report(path, data)

            with patch("bencher.forge.write_report", side_effect=fail_key), self.assertRaises(OSError):
                write_generated(partial, generated)
            self.assertEqual((partial / "dataset.json").read_bytes(), generated.dataset)
            self.assertFalse((partial / "manifest.json").exists())
            with self.assertRaises(FileExistsError):
                write_generated(partial, generated)

    def test_cli_generates_and_evaluates_without_model_execution(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / "generated"
            command = [sys.executable, "-B", "-m", "bencher", "forge", "state-machine", "--seed", "42", "--tasks", "3", "--steps", "4", "--directory", str(directory)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual({path.name for path in directory.iterdir()}, {"dataset.json", "key.json", "manifest.json"})
            dataset = json.loads((directory / "dataset.json").read_bytes())
            responses = {
                "schema_version": 1, "dataset_id": dataset["id"], "dataset_version": dataset["version"],
                "system_id": "fixture", "condition_id": "unverified", "responses": [
                    {"task_id": task["id"], "trial": 0, "output": solve_rendered_prompt(task["prompt"])} for task in dataset["tasks"]
                ],
            }
            (root / "responses.json").write_bytes(encoded(responses))
            result = subprocess.run([
                sys.executable, "-B", "-m", "bencher", "evaluate", "--dataset", str(directory / "dataset.json"),
                "--key", str(directory / "key.json"), "--responses", str(root / "responses.json"), "--report", str(root / "report.json"),
            ], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((root / "report.json").read_bytes())["summary"]["macro_task_accuracy"], 1)
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(str(directory), result.stderr)
            command[command.index("42")] = "-1"
            result = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)
