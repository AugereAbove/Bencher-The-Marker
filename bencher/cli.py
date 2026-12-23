import argparse
import json
from pathlib import Path
import sys

from bencher import __version__
from bencher.adapters.ollama import DEFAULT_ENDPOINT, DiscoveryError, discover, discovery_report, inspect_model, inspection_report
from bencher.core import evaluate
from bencher.forge import generate_state_machine, verify_generated, write_generated
from bencher.meta import audit_dataset
from bencher.protocol import ProtocolError, parse_key, parse_responses, read_input
from bencher.report import build_report, write_report
from bencher.taxonomy import coverage, parse_registered_dataset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bencher", description="Evaluate saved text responses locally.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("evaluate", help="Grade saved responses without model execution.")
    command.add_argument("--dataset", type=Path, required=True)
    command.add_argument("--key", type=Path, required=True)
    command.add_argument("--responses", type=Path, required=True)
    command.add_argument("--report", type=Path, required=True)
    command.add_argument("--conditions", type=Path, help="Record a declared condition manifest; does not verify or enforce execution settings.")
    command.add_argument("--assume-independent-tasks", action="store_true", help="Assert independent tasks from a common target population to enable per-trial Wilson intervals.")
    coverage_command = commands.add_parser("coverage", help="Count declared dataset capability annotations.")
    coverage_command.add_argument("--dataset", type=Path, required=True)
    coverage_command.add_argument("--report", type=Path, required=True)
    discovery_command = commands.add_parser("discover", help="Read local Ollama model metadata without running inference.")
    discovery_command.add_argument("adapter", choices=("ollama",))
    discovery_command.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    discovery_command.add_argument("--report", type=Path, required=True)
    inspection_command = commands.add_parser("inspect", help="Read advertised Ollama capabilities without running inference.")
    inspection_command.add_argument("adapter", choices=("ollama",))
    inspection_command.add_argument("--model", required=True)
    inspection_command.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    inspection_command.add_argument("--report", type=Path, required=True)
    forge_command = commands.add_parser("forge", help="Generate experimental state-machine tasks and a separate private key.")
    forge_command.add_argument("generator", choices=("state-machine",))
    forge_command.add_argument("--seed", type=int, required=True)
    forge_command.add_argument("--tasks", type=int, default=20)
    forge_command.add_argument("--steps", type=int, default=12)
    forge_command.add_argument("--directory", type=Path, required=True)
    verification_command = commands.add_parser("verify", help="Check a Forge bundle against its generation manifest.")
    verification_command.add_argument("artifact", choices=("forge",))
    verification_command.add_argument("--directory", type=Path, required=True)
    audit_command = commands.add_parser("audit", help="Find exact repeated dataset prompts without model execution.")
    audit_command.add_argument("--dataset", type=Path, required=True)
    audit_command.add_argument("--report", type=Path, required=True)
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "audit":
            write_report(arguments.report, audit_dataset(read_input(arguments.dataset)))
            print("dataset audit complete")
            return 0
        if arguments.command == "verify":
            verify_generated(arguments.directory)
            print("verification complete")
            return 0
        if arguments.command == "forge":
            write_generated(arguments.directory, generate_state_machine(arguments.seed, arguments.tasks, arguments.steps))
            print("generation complete")
            return 0
        if arguments.command == "inspect":
            write_report(arguments.report, inspection_report(inspect_model(arguments.model, arguments.endpoint)))
            print("inspection complete")
            return 0
        if arguments.command == "discover":
            write_report(arguments.report, discovery_report(discover(arguments.endpoint)))
            print("discovery complete")
            return 0
        dataset_bytes = read_input(arguments.dataset)
        dataset = parse_registered_dataset(dataset_bytes)
        if arguments.command == "coverage":
            coverage_bytes = (json.dumps(coverage(dataset), indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8")
            write_report(arguments.report, coverage_bytes)
            print("coverage complete")
            return 0
        key_bytes = read_input(arguments.key)
        response_bytes = read_input(arguments.responses)
        condition_bytes = read_input(arguments.conditions) if arguments.conditions is not None else None
        evaluation = evaluate(dataset, parse_key(key_bytes), parse_responses(response_bytes))
        report = build_report(evaluation, dataset_bytes, key_bytes, response_bytes, arguments.assume_independent_tasks, condition_bytes)
        write_report(arguments.report, report)
    except DiscoveryError:
        print("bencher: metadata request failed; check the model, loopback endpoint and local Ollama service", file=sys.stderr)
        return 2
    except ProtocolError:
        print("bencher: input validation failed; check the versioned schemas and task/trial coverage", file=sys.stderr)
        return 2
    except OSError:
        print("bencher: file operation failed; check readable inputs and a new report path in an existing writable directory", file=sys.stderr)
        return 2
    print("evaluation complete")
    return 0
