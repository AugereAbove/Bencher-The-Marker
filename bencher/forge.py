from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from bencher.protocol import ProtocolError, decode_json, parse_key, read_input
from bencher.report import sha256, write_report
from bencher.taxonomy import parse_registered_dataset


GENERATOR_VERSION = "state-machine-v1"


@dataclass(frozen=True)
class GeneratedBenchmark:
    dataset: bytes
    key: bytes
    manifest: bytes


def encode_document(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")


def generate_state_machine(seed: int, task_count: int = 20, steps: int = 12) -> GeneratedBenchmark:
    if type(seed) is not int or not 0 <= seed < 2 ** 64:
        raise ProtocolError("seed must be an unsigned 64-bit integer")
    if type(task_count) is not int or not 1 <= task_count <= 1000:
        raise ProtocolError("task count must be between 1 and 1000")
    if type(steps) is not int or not 1 <= steps <= 64:
        raise ProtocolError("steps must be between 1 and 64")
    dataset_id = f"state-machine-{seed}-{task_count}-{steps}"
    tasks = []
    answers = []
    for index in range(task_count):
        material = f"{GENERATOR_VERSION}:{seed}:{index}".encode("ascii")
        sampled = hashlib.shake_256(material).digest(9 + steps)
        transitions = tuple((sampled[state * 2] & 3, sampled[state * 2 + 1] & 3) for state in range(4))
        start = sampled[8] & 3
        actions = tuple(value & 1 for value in sampled[9:])
        final = start
        for action in actions:
            final = transitions[final][action]
        mapping = tuple(range(4))
        for action in actions:
            mapping = tuple(transitions[state][action] for state in mapping)
        if final != mapping[start]:
            raise ProtocolError("reference solver disagreement")
        rows = [f"s{state}: a -> s{targets[0]}, b -> s{targets[1]}" for state, targets in enumerate(transitions)]
        prompt = "\n".join([
            "Follow this deterministic state machine. Each action uses the current state's row.",
            *rows,
            f"Start: s{start}",
            "Actions: " + " ".join("ab"[action] for action in actions),
            "Return only the final state label (s0, s1, s2 or s3).",
        ])
        task_id = f"task-{index}"
        tasks.append({"id": task_id, "prompt": prompt, "capability": "reasoning.deductive"})
        answers.append({"task_id": task_id, "accepted": [f"s{final}"]})
    dataset = encode_document({"schema_version": 1, "id": dataset_id, "version": "1", "taxonomy_version": "1", "tasks": tasks})
    key = encode_document({"schema_version": 1, "dataset_id": dataset_id, "dataset_version": "1", "answers": answers})
    parse_registered_dataset(dataset)
    parse_key(key)
    manifest = encode_document({
        "schema_version": 1, "generator": GENERATOR_VERSION, "seed": seed,
        "task_count": task_count, "steps": steps, "state_count": 4, "action_count": 2,
        "dataset_sha256": sha256(dataset), "answer_key_sha256": sha256(key),
        "unique_prompt_count": len({task["prompt"] for task in tasks}),
        "ground_truth_check": "direct-simulation-and-map-composition",
        "benchmark_validity_verified": False,
    })
    return GeneratedBenchmark(dataset, key, manifest)


def write_generated(directory: Path, benchmark: GeneratedBenchmark) -> None:
    directory.mkdir()
    write_report(directory / "dataset.json", benchmark.dataset)
    write_report(directory / "key.json", benchmark.key)
    write_report(directory / "manifest.json", benchmark.manifest)


def verify_generated(directory: Path) -> None:
    manifest = decode_json(read_input(directory / "manifest.json"))
    if not isinstance(manifest, dict):
        raise ProtocolError("invalid generation manifest")
    seed, task_count, steps = manifest.get("seed"), manifest.get("task_count"), manifest.get("steps")
    if type(seed) is not int or type(task_count) is not int or type(steps) is not int:
        raise ProtocolError("invalid generation parameters")
    if manifest.get("generator") != GENERATOR_VERSION:
        raise ProtocolError("unsupported generator version")
    expected = generate_state_machine(seed, task_count, steps)
    if encode_document(manifest) != expected.manifest:
        raise ProtocolError("generation manifest does not reproduce")
    dataset = read_input(directory / "dataset.json")
    key = read_input(directory / "key.json")
    if dataset != expected.dataset or key != expected.key:
        raise ProtocolError("generated files do not reproduce")
