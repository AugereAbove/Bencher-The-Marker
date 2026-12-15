# Architecture

Bencher currently uses a single Python package with no runtime dependencies.

| Responsibility | Current implementation |
| --- | --- |
| Bencher Protocol | `protocol.py`: immutable records, strict JSON parsers and bounds |
| Condition provenance | `conditions.py`: declared execution settings with strict parsing and identity binding in reports |
| Adapter metadata | `adapters/ollama.py`: bounded read-only loopback discovery and advertised-capability inspection |
| Bencher Core | `core.py`: dataset alignment, balanced trials and exact grading |
| Bencher CLI | `cli.py`, `__main__.py`: evaluate, coverage, Ollama discovery and inspection commands |
| Bencher Stats | `stats.py`: descriptive summaries and conditional Wilson intervals |
| Bencher Registry | `taxonomy.py`, `taxonomy.json`: versioned capability identifiers |
| Bencher SDK | Importable modules; public API stability is not guaranteed yet |
| Bencher Studio | Planned; no UI exists |
| Bencher Forge | Planned procedural task generation |
| Bencher Meta | Planned benchmark validity and release gates; grader unit tests exist |
| Bencher Index | Planned comparable-result catalog |
| Bencher Research | Methodology and coverage documents; no research service |

The CLI loads each bounded input once. Registered dataset annotations are checked
against the packaged taxonomy. Core evaluation aligns the dataset, key and responses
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
