from dataclasses import dataclass
from statistics import fmean

from bencher.core import Evaluation, ItemScore
from bencher.protocol import MAX_ITEMS, ProtocolError


@dataclass(frozen=True)
class TaskDelta:
    task_id: str
    trials: int
    accuracy_delta: float


@dataclass(frozen=True)
class PairedSummary:
    left_system_id: str
    right_system_id: str
    condition_id: str
    task_count: int
    paired_attempt_count: int
    both_pass: int
    left_only: int
    right_only: int
    both_fail: int
    left_failed_attempts: int
    right_failed_attempts: int
    macro_task_accuracy_delta: float
    tasks: tuple[TaskDelta, ...]
    conditions_verified: bool = False
    identities_verified: bool = False
    grading_verified: bool = False


def index_evaluation(evaluation: Evaluation) -> dict[tuple[str, int], ItemScore]:
    if not 1 <= len(evaluation.scores) <= MAX_ITEMS:
        raise ProtocolError("invalid comparison attempt count")
    indexed = {(score.task_id, score.trial): score for score in evaluation.scores}
    if len(indexed) != len(evaluation.scores):
        raise ProtocolError("duplicate comparison pair")
    trials: dict[str, set[int]] = {}
    for task_id, trial in indexed:
        trials.setdefault(task_id, set()).add(trial)
    if set(trials) != {task.id for task in evaluation.dataset.tasks}:
        raise ProtocolError("comparison tasks do not cover the dataset")
    expected = set(evaluation.trial_ids) if evaluation.trial_ids is not None else next(iter(trials.values()))
    if any(values != expected for values in trials.values()):
        raise ProtocolError("unbalanced comparison trials")
    return indexed


def paired_summary(left: Evaluation, right: Evaluation) -> PairedSummary:
    if left.dataset != right.dataset or left.condition_id != right.condition_id or left.trial_ids != right.trial_ids:
        raise ProtocolError("incompatible comparison declarations")
    left_scores, right_scores = index_evaluation(left), index_evaluation(right)
    if left_scores.keys() != right_scores.keys():
        raise ProtocolError("comparison pair coverage mismatch")
    by_task: dict[str, list[int]] = {}
    both_pass = left_only = right_only = both_fail = 0
    for pair, first in left_scores.items():
        second = right_scores[pair]
        by_task.setdefault(pair[0], []).append(int(first.passed) - int(second.passed))
        both_pass += first.passed and second.passed
        left_only += first.passed and not second.passed
        right_only += second.passed and not first.passed
        both_fail += not first.passed and not second.passed
    tasks = tuple(TaskDelta(task_id, len(values), fmean(values)) for task_id, values in sorted(by_task.items()))
    return PairedSummary(
        left.system_id, right.system_id, left.condition_id, len(tasks), len(left_scores),
        both_pass, left_only, right_only, both_fail,
        sum(score.status != "ok" for score in left_scores.values()),
        sum(score.status != "ok" for score in right_scores.values()),
        fmean(task.accuracy_delta for task in tasks), tasks,
    )
