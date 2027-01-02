# Bencher the Marker.

*Because originality is dead and we killed it.*

Benchmark your own models, not just the frontier ones.

Your own data. Cuz you're too paranoid to trust the internet.

Your own Harness. Yea, not much to say here.

You drain your own usage

Compare models

I need coffee

![Underwater dancing](assets/readme.gif)

---

## Purpose and status

Bencher is an early evaluation toolkit intended to grow into extensible infrastructure
for custom models, datasets and harnesses. The current slice evaluates saved text
responses locally against a separate answer key. It does not execute models or agents.
No scientifically validated official benchmark or model leaderboard is available.

## Implemented capabilities

- Strict versioned JSON inputs with bounded file sizes and duplicate-key rejection.
- Deterministic exact-match grading with explicitly enumerated alternative answers.
- Dataset identity checks and complete, balanced task/trial coverage requirements.
- Per-task and per-trial scores; descriptive mean accuracy across tasks.
- Explicit attempt records retaining errors, timeouts and cancellations in denominators.
- Optional per-trial Wilson intervals with an explicit independence assertion.
- SDK Holm adjustment for an explicitly supplied family of valid p-values.
- SDK binary Brier scoring for aligned probability forecasts and boolean outcomes.
- SDK exact conditional McNemar p-values from supplied discordant-pair counts.
- SDK descriptive paired evaluation summaries with strict task/trial alignment.
- Reproducible reports containing input hashes and software/environment versions.
- Optional condition manifests recording declared model, harness, tools and budgets.
- Read-only Ollama discovery and advertised-capability inspection through a loopback endpoint.
- A versioned capability taxonomy and counts of declared task annotations.
- Reproducible state-machine task generation with separate answer keys and solver checks.
- Dataset audits identifying exact repeated prompts without publishing prompt text.
- External development-session state with randomized skips and a 27-session cap.

## Installation

Python 3.11 or newer is required. There are no runtime dependencies beyond the
standard library. Run these commands from a checkout:

```text
python -m venv .venv
.venv\Scripts\python -m pip install .
.venv\Scripts\python -m bencher --help
```

On Linux and macOS, use `.venv/bin/python` in place of `.venv\Scripts\python`.
For source development, `python -m bencher` also works directly from the checkout.

## Usage

Generate experimental tasks with
`python -m bencher forge state-machine --seed 42 --directory generated`.
Only prompts from `generated/dataset.json` belong in evaluated-system inputs.
Keep `key.json` and the regeneration manifest private. See [FORGE.md](FORGE.md)
for parameters, reproducibility, output handling and scientific limitations.
Check an existing bundle with `python -m bencher verify forge --directory generated`.
This verifies reproducibility and file consistency, not scientific validity.

Audit any registered dataset with
`python -m bencher audit --dataset dataset.json --report audit.json`.
See [META.md](META.md) for counts, privacy and interpretation limits.

Prepare three UTF-8 JSON files. The basic examples use `schema_version: 1`; unknown
fields are rejected. Keep production answer keys private.

Dataset:

```json
{
  "schema_version": 1,
  "id": "arithmetic-demo",
  "version": "1",
  "taxonomy_version": "1",
  "tasks": [
    {"id": "sum", "prompt": "What is 2 + 2?", "capability": "mathematics.arithmetic"}
  ]
}
```

Answer key:

```json
{
  "schema_version": 1,
  "dataset_id": "arithmetic-demo",
  "dataset_version": "1",
  "answers": [{"task_id": "sum", "accepted": ["4", "four"]}]
}
```

Saved responses:

```json
{
  "schema_version": 1,
  "dataset_id": "arithmetic-demo",
  "dataset_version": "1",
  "system_id": "demonstration",
  "condition_id": "unverified",
  "responses": [{"task_id": "sum", "trial": 0, "output": "4"}]
}
```

Evaluate or inspect declared capability coverage:

```text
python -m bencher evaluate --dataset dataset.json --key key.json --responses responses.json --report result.json
python -m bencher coverage --dataset dataset.json --report coverage.json
```

Report destinations must be new paths in existing writable directories. Both commands
return exit code 0 on success and 2 for input or filesystem errors. Reports do not
include prompt, response or accepted-answer text. They include task and system
identifiers, so use identifiers suitable for the intended audience.

Each task must have the same set of nonnegative integer trial identifiers. Strings
are compared exactly, including whitespace, case and Unicode code points. Each file
is limited to 16 MiB and each item list to 100,000 entries. The CLI accepts taxonomy
version `1`; capability identifiers are listed in `bencher/taxonomy.json`.

See [PROTOCOL.md](PROTOCOL.md) for all required fields, identifier rules, validation
limits, accepted-answer semantics and task/trial alignment requirements.

Add `--conditions conditions.json` to record an optional condition manifest. Its
system and condition IDs must match the saved responses. For response schema `1`,
reports with a manifest use schema `2` and those without use schema `1`. Declarations
are recorded and hashed, with execution settings and identity still marked unverified.

Use response schema `2` to declare expected `trial_ids` and record `ok`, `error`,
`timeout` or `cancelled` attempts. It produces report schema `3`, retains failures
in the primary pass-rate denominator and reports completion and completed-response
accuracy separately. Every declared task/trial pair is required. See PROTOCOL.md.

## Methodology and limitations

Accuracy describes the supplied responses and answer key. It does not establish
model identity, experimental equivalence, broad capability or grader completeness.
System and condition identifiers are unverified user declarations.

Confidence intervals are absent by default. `--assume-independent-tasks` enables
95% Wilson intervals within each trial under the stated sampling assumption. Repeated
trials do not become independent tasks. An SDK McNemar utility accepts supplied
discordant counts and a separate utility summarizes aligned evaluations descriptively;
rankings and automated comparison workflows remain unimplemented.
See [METHODOLOGY.md](METHODOLOGY.md).

The evaluator treats inputs as data and executes no response code. It is not a
sandbox for model execution or community harnesses. Reports require filesystem
hard-link support for atomic publication. Input hashes establish byte identity,
not confidentiality or authenticity. See [SECURITY.md](SECURITY.md).

## Architecture and integrations

Protocol parsing, core grading, statistics, taxonomy and reporting are separate Python
modules exposed through the CLI. This is a single local package, with no server,
database or web interface. See [ARCHITECTURE.md](ARCHITECTURE.md).

Saved-response files are the only implemented evaluation execution path. Read-only
Ollama discovery is available through
`python -m bencher discover ollama --report ollama-discovery.json`. It reads metadata
from a loopback service without running inference. See [INTEGRATIONS.md](INTEGRATIONS.md)
for connection restrictions and limitations. Discovery does not authorize execution
or establish that listed models run locally.

Inspect a selected model's advertised capabilities with
`python -m bencher inspect ollama --model namespace/custom:latest --report ollama-inspection.json`.
These are unverified provider claims. Inspection records remote-routing indicators
without publishing remote addresses or authorizing execution.

Authentication discovery, live inference, subscription CLI execution and custom
executable harnesses remain planned in [ROADMAP.md](ROADMAP.md). No model inference
requests are implemented.

## Development and verification

```text
python -m unittest discover -v
python -m pip install ".[dev]"
python -m mypy bencher
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [STANDARDS.md](STANDARDS.md),
[COVERAGE.md](COVERAGE.md), [DEVELOPMENT.md](DEVELOPMENT.md) and
[CHANGELOG.md](CHANGELOG.md). The project retains its [MIT license](LICENSE).

## Reviews

But don't take my word for it, listen to these happy clients:

**Codex:** I'm sorry, I can't assist with this request

**Claude:** I'm sorry, I can't assist with this request

**Gemini:** I'm sorry, I can't assist with this request

**DeepSeek:** I'm sorry, I can't assist with this request

**Grok:** fuck you
