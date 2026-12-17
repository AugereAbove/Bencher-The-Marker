from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile

from bencher import __version__
from bencher.conditions import parse_conditions
from bencher.core import Evaluation, GRADER_VERSION, evaluate
from bencher.protocol import ProtocolError, parse_key, parse_responses
from bencher.stats import summarize, summarize_attempts
from bencher.taxonomy import parse_registered_dataset


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_report(evaluation: Evaluation, dataset_bytes: bytes, key_bytes: bytes, response_bytes: bytes, assume_independent_tasks: bool = False, condition_bytes: bytes | None = None) -> bytes:
    reproduced = evaluate(parse_registered_dataset(dataset_bytes), parse_key(key_bytes), parse_responses(response_bytes))
    if evaluation != reproduced:
        raise ProtocolError("evaluation does not match report inputs")
    manifest = parse_conditions(condition_bytes) if condition_bytes is not None else None
    if manifest is not None and (manifest.id != evaluation.condition_id or manifest.system_id != evaluation.system_id):
        raise ProtocolError("condition manifest identity mismatch")
    provenance = {
        "dataset_sha256": sha256(dataset_bytes),
        "answer_key_sha256": sha256(key_bytes),
        "responses_sha256": sha256(response_bytes),
        "bencher_version": __version__,
        "python_version": platform.python_version(),
        "platform": platform.system(),
    }
    if condition_bytes is not None:
        provenance["conditions_sha256"] = sha256(condition_bytes)
    document: dict[str, object] = {
        "schema_version": 3 if evaluation.trial_ids is not None else (2 if manifest is not None else 1),
        "release_status": "experimental",
        "execution": "saved-responses-only",
        "dataset": {"id": evaluation.dataset.id, "version": evaluation.dataset.version, "taxonomy_version": evaluation.dataset.taxonomy_version},
        "system_id": evaluation.system_id,
        "condition_id": evaluation.condition_id,
        "identity_verified": False,
        "conditions_verified": False,
        "grader": GRADER_VERSION,
        "provenance": provenance,
        "assume_independent_tasks": assume_independent_tasks,
        "summary": asdict(summarize(evaluation, assume_independent_tasks)),
        "scores": [
            asdict(score) if evaluation.trial_ids is not None else {key: value for key, value in asdict(score).items() if key != "status"}
            for score in evaluation.scores
        ],
    }
    if evaluation.trial_ids is not None:
        document["response_schema_version"] = 2
        document["trial_ids"] = list(evaluation.trial_ids)
        document["primary_metric"] = "completion-adjusted-pass-rate"
        document["attempt_summary"] = asdict(summarize_attempts(evaluation))
    if manifest is not None:
        document["condition_manifest"] = {"schema_version": 1, **asdict(manifest)}
    encoded = json.dumps(document, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("utf-8")
    document["report_id"] = sha256(encoded)
    return (json.dumps(document, sort_keys=True, ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode("utf-8")


def write_report(path: Path, data: bytes) -> None:
    descriptor, name = tempfile.mkstemp(prefix=".bencher-", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink()
