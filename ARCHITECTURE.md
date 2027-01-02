# Architecture

Bencher currently uses a single Python package with no runtime dependencies.

| Responsibility | Current implementation |
| --- | --- |
| Bencher Protocol | `protocol.py`: immutable records, strict JSON parsers and bounds |
| Condition provenance | `conditions.py`: declared execution settings with strict parsing and identity binding in reports |
| Adapter metadata | `adapters/ollama.py`: bounded read-only loopback discovery and advertised-capability inspection |
| Bencher Core | `core.py`: dataset alignment, balanced trials and exact grading with per-task accepted-answer hash lookups |
| Paired summaries | `comparison.py`: aligned descriptive counts and task-averaged score differences; equivalence and grading provenance remain unverified |
| Bencher CLI | `cli.py`, `__main__.py`: evaluate, coverage, audit, forge/verify, Ollama discovery and inspection commands |
| Bencher Stats | `stats.py`: descriptive summaries, conditional Wilson intervals, SDK Holm adjustment, binary Brier scoring and exact McNemar p-values |
| Bencher Registry | `taxonomy.py`, `taxonomy.json`: versioned capability identifiers |
| Bencher SDK | Importable modules; public API stability is not guaranteed yet |
| Bencher Studio | Planned; no UI exists |
| Bencher Forge | `forge.py`: seeded state-machine tasks, separate keys, solver checks, generation manifests and bundle reproduction verification |
| Bencher Meta | `meta.py`: exact repeated-prompt audit with input provenance; broader validity and release gates remain planned |
| Bencher Index | Planned comparable-result catalog |
| Bencher Research | Methodology and coverage documents; no research service |

The CLI reads bounded input bytes, and report construction reparses them to check
that they reproduce the supplied evaluation. Registered dataset annotations are
checked against the packaged taxonomy. Core evaluation aligns dataset, key and responses
before scoring. Reports include scores, summaries, declared identities, input hashes
and runtime versions. Publication uses a flushed temporary file and an exclusive
hard link; existing destinations are never overwritten.

An optional condition file is parsed before report publication and must match the
evaluation's system/condition labels. Legacy responses produce report schema `2`
with conditions or `1` without. Explicit attempt records use response schema `2` and
report schema `3`, validating each task against the declared trial plan and exposing
status and completion summaries. Conditions remain unverified and do not activate
providers, tools or execution controls. Failed attempts are retained as non-passes;
they do not disappear from task/trial denominators.

Reports are byte-identical for identical inputs, options and recorded environment.
They omit timestamps and paths. This applies to grading saved text, not reproducing
the original model execution. Core assumes records came from the parsers; callers
constructing dataclasses directly must preserve their invariants.

Development scheduling is separate. `tools/session.py` stores local state outside
Git. The app supplies recurring execution; the repository supplies only the gate.

Each evaluation builds immutable hash sets from accepted alternatives once per task.
This avoids rescanning every alternative for every response under normal hash-table
behavior, at the cost of additional memory for the lookup sets. It preserves exact
string equality, failure handling and grader version `exact-match-v1`. Hash collisions
can still degrade lookup cost; this is not a CPU or memory isolation mechanism.
