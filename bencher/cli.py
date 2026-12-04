import argparse
from pathlib import Path
import sys

from bencher import __version__
from bencher.core import evaluate
from bencher.protocol import ProtocolError, parse_dataset, parse_key, parse_responses, read_input
from bencher.report import build_report, write_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bencher", description="Evaluate saved text responses locally.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("evaluate", help="Grade saved responses without model execution.")
    command.add_argument("--dataset", type=Path, required=True)
    command.add_argument("--key", type=Path, required=True)
    command.add_argument("--responses", type=Path, required=True)
    command.add_argument("--report", type=Path, required=True)
    command.add_argument("--assume-independent-tasks", action="store_true", help="Assert independent tasks from a common target population to enable per-trial Wilson intervals.")
    arguments = parser.parse_args(argv)
    try:
        dataset_bytes = read_input(arguments.dataset)
        key_bytes = read_input(arguments.key)
        response_bytes = read_input(arguments.responses)
        evaluation = evaluate(parse_dataset(dataset_bytes), parse_key(key_bytes), parse_responses(response_bytes))
        report = build_report(evaluation, dataset_bytes, key_bytes, response_bytes, arguments.assume_independent_tasks)
        write_report(arguments.report, report)
    except ProtocolError:
        print("bencher: input validation failed; check the versioned schemas and task/trial coverage", file=sys.stderr)
        return 2
    except OSError:
        print("bencher: file operation failed; check readable inputs and a new report path in an existing writable directory", file=sys.stderr)
        return 2
    print("evaluation complete")
    return 0
