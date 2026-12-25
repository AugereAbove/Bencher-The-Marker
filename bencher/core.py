from dataclasses import dataclass

from bencher.protocol import AnswerKey, AttemptStatus, Dataset, ProtocolError, ResponseSet


GRADER_VERSION = "exact-match-v1"


@dataclass(frozen=True)
class ItemScore:
    task_id: str
    capability: str
    trial: int
    passed: bool
    status: AttemptStatus = "ok"


@dataclass(frozen=True)
class Evaluation:
    dataset: Dataset
    system_id: str
    condition_id: str
    scores: tuple[ItemScore, ...]
    trial_ids: tuple[int, ...] | None = None


def evaluate(dataset: Dataset, key: AnswerKey, responses: ResponseSet) -> Evaluation:
    identity = (dataset.id, dataset.version)
    if (key.dataset_id, key.dataset_version) != identity or (responses.dataset_id, responses.dataset_version) != identity:
        raise ProtocolError("dataset identity mismatch")
    tasks = {task.id: task for task in dataset.tasks}
    answers = {answer.task_id: frozenset(answer.accepted) for answer in key.answers}
    if set(answers) != set(tasks):
        raise ProtocolError("answer key must cover exactly the dataset tasks")
    if {response.task_id for response in responses.responses} != set(tasks):
        raise ProtocolError("responses must cover exactly the dataset tasks")
    trial_sets: dict[str, set[int]] = {task_id: set() for task_id in tasks}
    for response in responses.responses:
        trial_sets[response.task_id].add(response.trial)
    expected_trials = set(responses.trial_ids) if responses.trial_ids is not None else trial_sets[next(iter(tasks))]
    if any(trials != expected_trials for trials in trial_sets.values()):
        raise ProtocolError("all tasks require identical trial identifiers")
    scores = tuple(
        ItemScore(response.task_id, tasks[response.task_id].capability, response.trial, response.status == "ok" and response.output in answers[response.task_id], response.status)
        for response in sorted(responses.responses, key=lambda item: (item.task_id, item.trial))
    )
    return Evaluation(dataset, responses.system_id, responses.condition_id, scores, responses.trial_ids)
