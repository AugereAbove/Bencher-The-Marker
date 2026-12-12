import json

from bencher.protocol import AnswerKey, Dataset, ResponseSet, parse_dataset, parse_key, parse_responses


def encoded(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def dataset_document() -> dict:
    return {"schema_version": 1, "id": "demo", "version": "1", "taxonomy_version": "1", "tasks": [
        {"id": "a", "prompt": "What is 2 + 2?", "capability": "mathematics.arithmetic"},
        {"id": "b", "prompt": "Translate cat into French.", "capability": "language.translation"},
    ]}


def key_document() -> dict:
    return {"schema_version": 1, "dataset_id": "demo", "dataset_version": "1", "answers": [
        {"task_id": "a", "accepted": ["4", "four"]}, {"task_id": "b", "accepted": ["chat"]},
    ]}


def response_document() -> dict:
    return {"schema_version": 1, "dataset_id": "demo", "dataset_version": "1", "system_id": "example", "condition_id": "unverified", "responses": [
        {"task_id": "a", "trial": 0, "output": "4"}, {"task_id": "b", "trial": 0, "output": "dog"},
    ]}


def inputs() -> tuple[Dataset, AnswerKey, ResponseSet]:
    return parse_dataset(encoded(dataset_document())), parse_key(encoded(key_document())), parse_responses(encoded(response_document()))


def condition_document() -> dict:
    return {
        "schema_version": 1, "id": "unverified", "system_id": "example",
        "model_id": "custom-model", "model_revision": None,
        "harness_id": "custom-harness", "harness_revision": "1",
        "execution_location": "local", "tool_permissions": ["calculator", "read-files"],
        "budgets": {"context_tokens": 4096, "reasoning_tokens": 0, "output_tokens": 256, "time_limit_ms": 30000},
    }


def attempt_document() -> dict:
    return {
        "schema_version": 2, "dataset_id": "demo", "dataset_version": "1",
        "system_id": "example", "condition_id": "unverified", "trial_ids": [0, 1],
        "responses": [
            {"task_id": "a", "trial": 0, "status": "ok", "output": "4"},
            {"task_id": "b", "trial": 0, "status": "timeout", "output": None},
            {"task_id": "a", "trial": 1, "status": "error", "output": None},
            {"task_id": "b", "trial": 1, "status": "cancelled", "output": None},
        ],
    }
