# Roadmap

## Current slice and next increments

Session 1 establishes local saved-response grading, strict validation, reproducible
reports, conditional intervals, taxonomy annotations and the external session gate.
It does not establish a universal evaluation platform. Work stays incremental.

Session 2 adds automated source-comment, required-document, README and license
preservation checks. These run locally as part of the existing test suite.

Session 3 adds CI for Ubuntu/Windows with Python 3.11/3.14 and an installed-wheel
check of the README examples. Hosted results must be inspected before claiming
cross-platform verification.

Session 4 documents the versioned input contract and adds regression tests for its
bounds, nested schemas, text semantics and task/trial alignment.

Session 5 adds optional declared condition manifests with separate model/harness
identity, execution location, tool permissions, budgets and input hashing. These
declarations do not authenticate settings or make conditions automatically comparable.

Session 6 adds explicit attempt statuses, declared trial-plan completeness checks
and separate completion statistics. Failures remain in scoring denominators.
Automatic collection, retry provenance and immutable plan/checkpoint integrity
remain incomplete.

Session 7 adds the first read-only adapter discovery operation for Ollama. It lists
version/model metadata from a loopback endpoint without running inference. Service
installation, authentication, capabilities and billing remain unverified.

Session 8 adds targeted Ollama inspection of advertised capabilities and remote-routing
indicators. These claims are unverified and do not authorize execution or establish
inference location. Live-server compatibility remains unmeasured.

Session 9 closes a report API provenance gap by requiring supplied input bytes to
reproduce the evaluation before report construction. This checks consistency, not
input authenticity or the origin of saved responses.

Session 10 rejects unpaired Unicode surrogates throughout decoded JSON, including
metadata and nested keys. Valid surrogate pairs and literal UTF-8 remain equivalent;
text matching still applies no normalization.

Session 11 adds the first Forge generator: seeded state-machine prompts, separate
keys and a reproducibility manifest. Two generation solvers and a backward solver
in tests check ground truth. Scientific validation remains open under C017.

Session 12 adds read-only Forge bundle verification, reproducing the declared
generator and checking all metadata plus exact dataset/key bytes. It provides
consistency evidence, not artifact authenticity or scientific release approval.

Session 13 introduces the first Meta dataset audit: exact repeated-prompt groups,
descriptive counts and input hashing without prompt disclosure. Dependence and
semantic redundancy remain open under C018; this is not a release approval gate.

Session 14 indexes accepted alternatives for grading, avoiding repeated tuple scans.
Operation-count regression fixtures, collision tests and a maximum-list fixture
check lookup work and unchanged semantics; no end-to-end speed claim is made.

Session 15 fixes Wilson quantile rounding near confidence one and validates bounds
against independent numerical references. Statistical sampling assumptions and the
remaining comparative statistics backlog are unchanged.

Session 16 adds an SDK Holm adjustment utility with bounded explicit families,
invalid-value rejection and closed-testing reference fixtures. Hypothesis tests,
comparison workflows and automatic correction provenance remain planned.

Session 17 adds SDK binary Brier scoring with strict aligned inputs and published
and exact-rational reference fixtures. Forecast collection, calibration analysis,
uncertainty estimates and report integration remain planned.

Session 18 adds the exact conditional McNemar SDK utility with bounded discordant
counts and exhaustive small-sample reference tests. Matched report comparisons,
effect sizes and dependence-aware analysis remain planned.

Session 19 adds descriptive paired evaluation summaries with strict task/trial
alignment and retained failures. Condition equivalence and shared grading provenance
remain unverified; automated inference and comparison report workflows are planned.

Next: extend one execution adapter with capability/billing provenance, isolation
and automatic attempt capture before expanding integration breadth.

## Remaining session planning

The budget is 27 working sessions, including the first slice. This allocation is
provisional and must change in response to evidence.

| Sessions | Intended focus | Required evidence |
| --- | --- | --- |
| 2–5 | Conformance, conditions, one execution adapter and isolation | Installation and end-to-end failure tests |
| 6–10 | Adapter contract and selected local/subscription CLI implementations | Official docs, authentication/billing checks, capability negotiation |
| 11–14 | Forge generators and deterministic/property verifiers | Independent references and adversarial grader fixtures |
| 15–18 | Paired comparisons, bootstrap, calibration and reliability | Published references, numerical fixtures and design assumptions |
| 19–22 | Meta validity, contamination and release gates | Measured grader errors and sampling/difficulty review |
| 23–25 | Studio, registry/index and SDK/protocol usability | Functional workflows and privacy checks |
| 26–27 | Reproducibility audit, coverage debt and release readiness | Verified acceptance matrix and disclosed gaps |

Session limits do not establish that all research questions can be resolved. Do not
declare capabilities complete solely to meet the deadline. Prefer one small coherent
increment per active session; random commit targets do not justify expanding scope.

## Adapter backlog

Ollama has read-only metadata discovery and inspection; its inference path and all other entries
remain planned. Verify official documentation before each
integration. Discover existing authentication without logging credentials; prefer
permitted subscription execution. Billing uncertainty requires explicit authorization.
Never silently fall back to paid API credits.

- Codex CLI, Claude Code, Command Code and OpenCode.
- Qwen Code, GitHub Copilot CLI and Cursor CLI.
- Ollama, LM Studio, llama.cpp and vLLM.
- Hugging Face Transformers, proprietary APIs and OpenAI-compatible endpoints.
- User-defined harnesses.

Adapters require installation, authentication and model discovery; capability
negotiation; structured parsing; rate-limit handling; checkpointing; and telemetry.
Distinguish local inference from cloud-backed CLI execution in reports.

## Scientific and security backlog

The SDK implements Holm adjustment, binary Brier scoring and exact conditional
McNemar p-values. Planned statistics: other paired tests, effect sizes,
additional multiple-comparison methods and integration,
hierarchical bootstrap, power analysis, item response theory, inter-rater agreement,
test-retest reliability, calibration and ranking stability. Implement each against
explicit experimental designs and independent numerical references.

Planned generators: synthetic languages, mathematical systems, fictional worlds,
causal environments, databases, software environments and organizations. Ground truth
needs independent verification and shortcut/contamination analysis.

Grading tiers: deterministic, property-based, independently calibrated model judges,
then human adjudication. Preserve uncertainty and disagreement.

Execution needs filesystem/network restrictions, timeouts, resource bounds, credential
protection and fixture isolation before accepting untrusted code. Meta must investigate
construct/predictive validity, accuracy, contamination, difficulty, redundancy,
shortcuts, sampling, reproducibility and ranking instability.
