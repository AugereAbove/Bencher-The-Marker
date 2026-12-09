from pathlib import Path
import tempfile
import unittest

from bencher.core import evaluate
from bencher.protocol import ProtocolError, decode_json, parse_dataset, parse_key, parse_responses, read_input
from tests.factories import dataset_document, encoded, inputs, key_document, response_document


class InputContractTests(unittest.TestCase):
    def test_json_and_file_byte_limits_are_inclusive(self) -> None:
        limit = 16 * 1024 * 1024
        data = b'"' + b"x" * (limit - 2) + b'"'
        self.assertEqual(len(decode_json(data)), limit - 2)
        with self.assertRaises(ProtocolError):
            decode_json(data + b" ")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_bytes(data)
            self.assertEqual(read_input(path), data)
            with path.open("ab") as stream:
                stream.write(b" ")
            with self.assertRaises(ProtocolError):
                read_input(path)

    def test_alternative_answer_list_limit_is_inclusive(self) -> None:
        document = key_document()
        document["answers"][0]["accepted"] = [str(number) for number in range(100_000)]
        self.assertEqual(len(parse_key(encoded(document)).answers[0].accepted), 100_000)
        document["answers"][0]["accepted"].append("overflow")
        with self.assertRaisesRegex(ProtocolError, "bounded item list"):
            parse_key(encoded(document))

    def test_collections_require_nonempty_lists(self) -> None:
        for factory, field, parser in (
            (dataset_document, "tasks", parse_dataset),
            (key_document, "answers", parse_key),
            (response_document, "responses", parse_responses),
        ):
            for value in ([], {}, None, "", 1, True):
                with self.subTest(field=field, value=value), self.assertRaises(ProtocolError):
                    document = factory()
                    document[field] = value
                    parser(encoded(document))

    def test_schema_version_is_an_integer_in_every_format(self) -> None:
        for factory, parser in ((dataset_document, parse_dataset), (key_document, parse_key), (response_document, parse_responses)):
            for value in (True, 1.0, "1", None, 0, 2):
                with self.subTest(format=parser.__name__, value=value), self.assertRaises(ProtocolError):
                    document = factory()
                    document["schema_version"] = value
                    parser(encoded(document))

    def test_nested_records_reject_missing_and_extra_fields(self) -> None:
        for factory, field, parser in (
            (dataset_document, "tasks", parse_dataset),
            (key_document, "answers", parse_key),
            (response_document, "responses", parse_responses),
        ):
            for mutation in ("missing", "extra"):
                with self.subTest(field=field, mutation=mutation), self.assertRaises(ProtocolError):
                    document = factory()
                    if mutation == "missing":
                        document[field][0].pop(next(iter(document[field][0])))
                    else:
                        document[field][0]["unexpected"] = "value"
                    parser(encoded(document))

    def test_alternative_answers_require_distinct_strings(self) -> None:
        for accepted in ([], ["4", "4"], [4], [None], [True], "4"):
            with self.subTest(accepted=accepted), self.assertRaises(ProtocolError):
                document = key_document()
                document["answers"][0]["accepted"] = accepted
                parse_key(encoded(document))
        document = key_document()
        document["answers"][0]["accepted"] = ["", "4", " 4", "4 "]
        self.assertEqual(parse_key(encoded(document)).answers[0].accepted, ("", "4", " 4", "4 "))

    def test_identifiers_allow_only_bounded_ascii_tokens(self) -> None:
        document = dataset_document()
        document["id"] = "a" * 128
        self.assertEqual(parse_dataset(encoded(document)).id, "a" * 128)
        for value in ("a" * 129, "", " ", "a b", "a/b", "a\\b", "caf\u00e9", None, 1):
            with self.subTest(value=value), self.assertRaises(ProtocolError):
                document = dataset_document()
                document["id"] = value
                parse_dataset(encoded(document))

    def test_prompts_need_nonblank_text_and_outputs_need_strings(self) -> None:
        for value in ("", " \t\n", None, True, 4):
            with self.subTest(prompt=value), self.assertRaises(ProtocolError):
                document = dataset_document()
                document["tasks"][0]["prompt"] = value
                parse_dataset(encoded(document))
        for value in (None, False, 4, [], {}):
            with self.subTest(output=value), self.assertRaises(ProtocolError):
                document = response_document()
                document["responses"][0]["output"] = value
                parse_responses(encoded(document))

    def test_duplicate_keys_are_rejected_inside_nested_objects(self) -> None:
        for data in (b'{"outer":{"key":1,"key":2}}', b'[{"key":1,"key":2}]', b'{"key":1,"k\\u0065y":2}'):
            with self.subTest(data=data), self.assertRaises(ProtocolError):
                decode_json(data)

    def test_trial_identifiers_need_not_be_contiguous_or_ordered(self) -> None:
        dataset, key, _ = inputs()
        document = response_document()
        document["responses"] = [
            {"task_id": "b", "trial": 9, "output": "chat"},
            {"task_id": "a", "trial": 4, "output": "4"},
            {"task_id": "a", "trial": 9, "output": "wrong"},
            {"task_id": "b", "trial": 4, "output": "wrong"},
        ]
        first = evaluate(dataset, key, parse_responses(encoded(document)))
        self.assertEqual([(score.task_id, score.trial, score.passed) for score in first.scores], [
            ("a", 4, True), ("a", 9, False), ("b", 4, False), ("b", 9, True),
        ])
        document["responses"].reverse()
        self.assertEqual(first, evaluate(dataset, key, parse_responses(encoded(document))))

    def test_answer_key_identity_and_extra_task_are_rejected(self) -> None:
        dataset, _, responses = inputs()
        for field in ("dataset_id", "dataset_version"):
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                document = key_document()
                document[field] = "other"
                evaluate(dataset, parse_key(encoded(document)), responses)
        document = key_document()
        document["answers"].append({"task_id": "extra", "accepted": ["answer"]})
        with self.assertRaises(ProtocolError):
            evaluate(dataset, parse_key(encoded(document)), responses)
