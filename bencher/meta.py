import json

from bencher import __version__
from bencher.report import sha256
from bencher.taxonomy import parse_registered_dataset


def audit_dataset(data: bytes) -> bytes:
    dataset = parse_registered_dataset(data)
    by_prompt: dict[str, list[str]] = {}
    for task in dataset.tasks:
        by_prompt.setdefault(task.prompt, []).append(task.id)
    duplicates = sorted(sorted(identifiers) for identifiers in by_prompt.values() if len(identifiers) > 1)
    document = {
        "schema_version": 1,
        "operation": "dataset-audit",
        "check_version": "exact-prompt-v1",
        "bencher_version": __version__,
        "dataset": {"id": dataset.id, "version": dataset.version, "taxonomy_version": dataset.taxonomy_version},
        "dataset_sha256": sha256(data),
        "task_count": len(dataset.tasks),
        "unique_prompt_count": len(by_prompt),
        "duplicate_group_count": len(duplicates),
        "tasks_in_duplicate_groups": sum(len(group) for group in duplicates),
        "excess_duplicate_tasks": len(dataset.tasks) - len(by_prompt),
        "duplicate_prompt_groups": duplicates,
        "sampling_independence_verified": False,
        "benchmark_validity_verified": False,
    }
    return (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")
