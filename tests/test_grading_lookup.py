from dataclasses import replace
import unittest

from bencher.core import evaluate
from bencher.protocol import Answer, AnswerKey, Dataset, Response, ResponseSet, Task, parse_key, parse_responses
from tests.factories import encoded


class CountedText(str):
    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other: object) -> bool:
        type(self).comparisons += 1
        return str.__eq__(self, other)


class CollidingText(str):
    def __hash__(self) -> int:
        return 0


class GradingLookupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataset = Dataset("lookup", "1", "1", (Task("task", "Choose an answer.", "reasoning.deductive"),))

    def test_many_alternatives_do_not_require_scanning_for_each_response(self) -> None:
        accepted = tuple(CountedText(f"answer-{index}") for index in range(1000))
        key = AnswerKey("lookup", "1", (Answer("task", accepted),))
        responses = ResponseSet("lookup", "1", "fixture", "unverified", tuple(
            Response("task", trial, "answer-999" if trial % 2 else "absent") for trial in range(100)
        ))
        CountedText.comparisons = 0
        result = evaluate(self.dataset, key, responses)
        self.assertEqual(sum(score.passed for score in result.scores), 50)
        self.assertLess(CountedText.comparisons, 1000)

    def test_hash_collisions_preserve_string_equality(self) -> None:
        accepted = tuple(CollidingText(str(index)) for index in range(20))
        key = AnswerKey("lookup", "1", (Answer("task", accepted),))
        outputs = tuple(CollidingText(str(index)) for index in range(30))
        responses = ResponseSet("lookup", "1", "fixture", "unverified", tuple(Response("task", index, output) for index, output in enumerate(outputs)))
        self.assertEqual([score.passed for score in evaluate(self.dataset, key, responses).scores], [output in accepted for output in outputs])

    def test_exact_matching_and_failure_statuses_retain_tuple_semantics(self) -> None:
        accepted = ("", "4", "four", "é", "four")
        key = AnswerKey("lookup", "1", (Answer("task", accepted),))
        outputs = ("", "4", "four", "FOUR", "4 ", "é", "e\u0301", "absent")
        responses = ResponseSet("lookup", "1", "fixture", "unverified", tuple(Response("task", trial, output) for trial, output in enumerate(outputs)))
        result = evaluate(self.dataset, key, responses)
        self.assertEqual([score.passed for score in result.scores], [output in accepted for output in outputs])
        failed = replace(responses, responses=tuple(Response("task", trial, None, status) for trial, status in enumerate(("error", "timeout", "cancelled"))))
        self.assertFalse(any(score.passed for score in evaluate(self.dataset, key, failed).scores))

    def test_maximum_alternative_list_with_repeated_trials(self) -> None:
        key = parse_key(encoded({"schema_version": 1, "dataset_id": "lookup", "dataset_version": "1", "answers": [
            {"task_id": "task", "accepted": [str(index) for index in range(100_000)]},
        ]}))
        responses = parse_responses(encoded({
            "schema_version": 1, "dataset_id": "lookup", "dataset_version": "1", "system_id": "fixture", "condition_id": "unverified",
            "responses": [{"task_id": "task", "trial": trial, "output": "99999"} for trial in range(100)],
        }))
        self.assertTrue(all(score.passed for score in evaluate(self.dataset, key, responses).scores))
