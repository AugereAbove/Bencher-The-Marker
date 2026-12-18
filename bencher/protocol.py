from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Literal, TypeAlias, cast


JsonValue: TypeAlias = "None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]"
MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_ITEMS = 100_000
AttemptStatus = Literal["ok", "error", "timeout", "cancelled"]


class ProtocolError(ValueError):
    pass


def unique_object(pairs: list[tuple[str, JsonValue]]) -> dict[str, JsonValue]:
    result: dict[str, JsonValue] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value: str) -> JsonValue:
    raise ProtocolError("non-finite JSON number")


def finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ProtocolError("non-finite JSON number")
    return number


def validate_unicode(value: JsonValue) -> None:
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            if any(0xD800 <= ord(character) <= 0xDFFF for character in item):
                raise ProtocolError("unpaired Unicode surrogate")
        elif isinstance(item, dict):
            pending.extend(item.keys())
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)


def decode_json(data: bytes) -> JsonValue:
    if len(data) > MAX_INPUT_BYTES:
        raise ProtocolError("input exceeds byte limit")
    try:
        value: JsonValue = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant, parse_float=finite_float)
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as error:
        raise ProtocolError("invalid JSON input") from error
    validate_unicode(value)
    return value


def read_input(path: Path) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ProtocolError("input exceeds byte limit")
    return data


def object_fields(value: JsonValue, required: set[str]) -> dict[str, JsonValue]:
    if not isinstance(value, dict) or set(value) != required:
        raise ProtocolError("object fields do not match schema")
    return value


def nonempty_text(value: JsonValue) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProtocolError("expected nonempty text")
    return value


def identifier(value: JsonValue) -> str:
    text = nonempty_text(value)
    if len(text) > 128 or any(character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for character in text):
        raise ProtocolError("invalid identifier")
    return text


def versioned(value: JsonValue, fields: set[str]) -> dict[str, JsonValue]:
    obj = object_fields(value, fields | {"schema_version"})
    if type(obj["schema_version"]) is not int or obj["schema_version"] != 1:
        raise ProtocolError("unsupported schema version")
    return obj


def item_list(value: JsonValue) -> list[JsonValue]:
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_ITEMS:
        raise ProtocolError("expected nonempty bounded item list")
    return value


def require_unique(identifiers: list[str]) -> None:
    if len(set(identifiers)) != len(identifiers):
        raise ProtocolError("duplicate identifier")


@dataclass(frozen=True)
class Task:
    id: str
    prompt: str
    capability: str


@dataclass(frozen=True)
class Dataset:
    id: str
    version: str
    taxonomy_version: str
    tasks: tuple[Task, ...]


@dataclass(frozen=True)
class Answer:
    task_id: str
    accepted: tuple[str, ...]


@dataclass(frozen=True)
class AnswerKey:
    dataset_id: str
    dataset_version: str
    answers: tuple[Answer, ...]


@dataclass(frozen=True)
class Response:
    task_id: str
    trial: int
    output: str | None
    status: AttemptStatus = "ok"


@dataclass(frozen=True)
class ResponseSet:
    dataset_id: str
    dataset_version: str
    system_id: str
    condition_id: str
    responses: tuple[Response, ...]
    trial_ids: tuple[int, ...] | None = None


def parse_dataset(data: bytes) -> Dataset:
    obj = versioned(decode_json(data), {"id", "version", "taxonomy_version", "tasks"})
    tasks = []
    for item in item_list(obj["tasks"]):
        task = object_fields(item, {"id", "prompt", "capability"})
        tasks.append(Task(identifier(task["id"]), nonempty_text(task["prompt"]), identifier(task["capability"])))
    require_unique([task.id for task in tasks])
    return Dataset(identifier(obj["id"]), identifier(obj["version"]), identifier(obj["taxonomy_version"]), tuple(tasks))


def parse_key(data: bytes) -> AnswerKey:
    obj = versioned(decode_json(data), {"dataset_id", "dataset_version", "answers"})
    answers = []
    for item in item_list(obj["answers"]):
        answer = object_fields(item, {"task_id", "accepted"})
        accepted = item_list(answer["accepted"])
        if any(not isinstance(value, str) for value in accepted):
            raise ProtocolError("accepted answers must be strings")
        texts = tuple(value for value in accepted if isinstance(value, str))
        require_unique(list(texts))
        answers.append(Answer(identifier(answer["task_id"]), texts))
    require_unique([answer.task_id for answer in answers])
    return AnswerKey(identifier(obj["dataset_id"]), identifier(obj["dataset_version"]), tuple(answers))


def parse_responses(data: bytes) -> ResponseSet:
    raw = decode_json(data)
    if not isinstance(raw, dict):
        raise ProtocolError("expected response object")
    schema = raw.get("schema_version")
    if type(schema) is not int or schema not in (1, 2):
        raise ProtocolError("unsupported response schema version")
    fields = {"schema_version", "dataset_id", "dataset_version", "system_id", "condition_id", "responses"}
    obj = object_fields(raw, fields | ({"trial_ids"} if schema == 2 else set()))
    trial_ids = None
    if schema == 2:
        declared = [trial_identifier(value) for value in item_list(obj["trial_ids"])]
        if len(set(declared)) != len(declared):
            raise ProtocolError("duplicate declared trial identifier")
        trial_ids = tuple(sorted(declared))
    responses = []
    for item in item_list(obj["responses"]):
        response = object_fields(item, {"task_id", "trial", "output"} | ({"status"} if schema == 2 else set()))
        trial = trial_identifier(response["trial"])
        output = response["output"]
        status = response["status"] if schema == 2 else "ok"
        if not isinstance(status, str) or status not in ("ok", "error", "timeout", "cancelled"):
            raise ProtocolError("invalid attempt status")
        if status == "ok":
            if not isinstance(output, str):
                raise ProtocolError("completed response output must be text")
        elif output is not None:
            raise ProtocolError("failed attempt output must be null")
        responses.append(Response(identifier(response["task_id"]), trial, output, cast(AttemptStatus, status)))
    pairs = [(response.task_id, response.trial) for response in responses]
    if len(set(pairs)) != len(pairs):
        raise ProtocolError("duplicate task/trial response")
    return ResponseSet(identifier(obj["dataset_id"]), identifier(obj["dataset_version"]), identifier(obj["system_id"]), identifier(obj["condition_id"]), tuple(responses), trial_ids)


def trial_identifier(value: JsonValue) -> int:
    if type(value) is not int or value < 0:
        raise ProtocolError("trial must be a nonnegative integer")
    return value
