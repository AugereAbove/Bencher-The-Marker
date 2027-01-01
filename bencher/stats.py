from collections.abc import Sequence
from dataclasses import dataclass
import math
from statistics import NormalDist, fmean

from bencher.core import Evaluation
from bencher.protocol import MAX_ITEMS, AttemptStatus


@dataclass(frozen=True)
class Interval:
    method: str
    confidence: float
    lower: float
    upper: float
    sampling_unit: str
    assumption: str


@dataclass(frozen=True)
class TaskSummary:
    task_id: str
    trials: int
    passes: int
    accuracy: float


@dataclass(frozen=True)
class TrialSummary:
    trial: int
    tasks: int
    passes: int
    accuracy: float
    interval: Interval | None


@dataclass(frozen=True)
class Summary:
    task_count: int
    trial_count: int
    response_count: int
    macro_task_accuracy: float
    tasks: tuple[TaskSummary, ...]
    trials: tuple[TrialSummary, ...]


@dataclass(frozen=True)
class AttemptSummary:
    attempt_count: int
    completed_count: int
    failed_count: int
    completion_rate: float
    completed_response_accuracy: float | None
    status_counts: dict[AttemptStatus, int]


def summarize_attempts(evaluation: Evaluation) -> AttemptSummary:
    counts: dict[AttemptStatus, int] = {"ok": 0, "error": 0, "timeout": 0, "cancelled": 0}
    for score in evaluation.scores:
        counts[score.status] += 1
    total = len(evaluation.scores)
    if not total:
        raise ValueError("cannot summarize an empty evaluation")
    completed = counts["ok"]
    passes = sum(score.passed for score in evaluation.scores if score.status == "ok")
    return AttemptSummary(total, completed, total - completed, completed / total, passes / completed if completed else None, counts)


def wilson(passes: int, total: int, confidence: float = 0.95) -> Interval:
    if type(passes) is not int or type(total) is not int or total <= 0 or not 0 <= passes <= total:
        raise ValueError("invalid binomial counts")
    if isinstance(confidence, bool) or not math.isfinite(confidence) or not 0 < confidence < 1:
        raise ValueError("confidence must be finite and between zero and one")
    quantile = -NormalDist().inv_cdf((1 - confidence) / 2)
    squared = quantile * quantile
    proportion = passes / total
    denominator = 1 + squared / total
    center = (proportion + squared / (2 * total)) / denominator
    radius = quantile * math.sqrt(proportion * (1 - proportion) / total + squared / (4 * total * total)) / denominator
    lower = 0.0 if passes == 0 else max(0.0, center - radius)
    upper = 1.0 if passes == total else min(1.0, center + radius)
    return Interval("wilson-score", confidence, lower, upper, "task within one trial", "independent tasks sampled from a common target population")


def mcnemar_exact(left_only: int, right_only: int) -> float:
    if type(left_only) is not int or type(right_only) is not int or left_only < 0 or right_only < 0:
        raise ValueError("discordant counts must be nonnegative integers")
    total = left_only + right_only
    if total > MAX_ITEMS:
        raise ValueError("discordant pair count exceeds limit")
    if abs(left_only - right_only) <= 1:
        return 1.0
    term = tail = 1
    for index in range(1, min(left_only, right_only) + 1):
        term = term * (total - index + 1) // index
        tail += term
    return min(1.0, (2 * tail) / (1 << total))


def binary_brier_score(probabilities: Sequence[float], outcomes: Sequence[bool]) -> float:
    count = len(probabilities)
    if not 1 <= count <= MAX_ITEMS or len(outcomes) != count:
        raise ValueError("expected aligned nonempty bounded forecasts and outcomes")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1 for value in probabilities):
        raise ValueError("probabilities must be finite numbers between zero and one")
    if any(type(outcome) is not bool for outcome in outcomes):
        raise ValueError("outcomes must be booleans")
    return math.fsum((probability - int(outcome)) ** 2 for probability, outcome in zip(probabilities, outcomes, strict=True)) / count


def holm_adjust(p_values: Sequence[float]) -> tuple[float, ...]:
    count = len(p_values)
    if not 1 <= count <= MAX_ITEMS:
        raise ValueError("expected a nonempty bounded p-value family")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1 for value in p_values):
        raise ValueError("p-values must be finite numbers between zero and one")
    adjusted = [0.0] * count
    previous = 0.0
    for rank, (index, value) in enumerate(sorted(enumerate(p_values), key=lambda item: item[1])):
        previous = max(previous, min(1.0, (count - rank) * value))
        adjusted[index] = previous
    return tuple(adjusted)


def summarize(evaluation: Evaluation, assume_independent_tasks: bool = False) -> Summary:
    by_task: dict[str, list[bool]] = {}
    by_trial: dict[int, list[bool]] = {}
    for score in evaluation.scores:
        by_task.setdefault(score.task_id, []).append(score.passed)
        by_trial.setdefault(score.trial, []).append(score.passed)
    if not by_task:
        raise ValueError("cannot summarize an empty evaluation")
    tasks = tuple(
        TaskSummary(task_id, len(values), sum(values), sum(values) / len(values))
        for task_id, values in sorted(by_task.items())
    )
    trials = tuple(
        TrialSummary(trial, len(values), sum(values), sum(values) / len(values), wilson(sum(values), len(values)) if assume_independent_tasks else None)
        for trial, values in sorted(by_trial.items())
    )
    return Summary(len(tasks), len(trials), len(evaluation.scores), fmean(task.accuracy for task in tasks), tasks, trials)
