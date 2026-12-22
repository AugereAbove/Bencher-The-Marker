# State-machine task generation

Forge currently implements one experimental generator, `state-machine-v1`.
It produces text tasks for a four-state deterministic machine with actions `a`
and `b`. Each prompt contains the entire transition table, a start state and an
action sequence, then requests only the final state label. The capability annotation
`reasoning.deductive` is a declaration, not independently established construct validity.

```text
python -m bencher forge state-machine --seed 42 --tasks 20 --steps 12 --directory generated
```

`--seed` is required and ranges from 0 to 18446744073709551615. Task count defaults
to 20 and ranges from 1 to 1000; steps defaults to 12 and ranges from 1 to 64.
The directory must not exist, and its parent must exist. No model or network request
is made. Successful generation creates three UTF-8 files:

| File | Role | Evaluated-system access |
| --- | --- | --- |
| `dataset.json` | Dataset schema 1 with prompts and capability annotations | Supply only this file's prompts |
| `key.json` | Separate answer-key schema 1 | Keep private and outside evaluated-system access |
| `manifest.json` | Generator version, seed, parameters, hashes and checks | Keep private; its seed regenerates the answer key |

The files work with the existing `evaluate` and `coverage` commands. Generate or
collect a compatible response file separately; Forge performs no model execution.
The manifest hashes the exact dataset/key bytes. It records unique prompt count,
solver agreement and `benchmark_validity_verified: false`. It contains no runtime
timestamps or paths. It is not a signed attestation or an official release gate.

The command creates the directory exclusively, then publishes dataset, key and
manifest in that order using exclusive file publication. Existing directories and
files are never overwritten. The three-file operation is not atomic. A filesystem
failure can leave an incomplete directory; absence of the final manifest indicates
incompletion. Inspect and remove incomplete output manually before retrying with
that path. Validate manifest hashes before relying on a previously generated bundle.
Files use normal local filesystem permissions; directory separation is not a sandbox.

## Reproducibility contract

Verify an existing bundle before using it:

```text
python -m bencher verify forge --directory generated
```

Verification reads only `manifest.json`, `dataset.json` and `key.json`, each through
the 16 MiB input limit. It accepts only the implemented generator version and valid
generation parameters, regenerates the expected bundle with its solver checks, then
compares every manifest field and the exact generated dataset/key bytes. Unknown,
missing or incorrectly typed manifest fields fail. Manifest JSON whitespace and key
order may differ; dataset/key whitespace changes fail because their hashes and
regenerated identity refer to exact bytes. Manually edited datasets are outside this
verification contract and can still be graded through the ordinary evaluator.

Success prints `verification complete` and exits 0. Missing files, invalid data and
inconsistent bundles exit 2 with sanitized errors. No files are created or repaired;
unsupported versions have no fallback. Verification checks the bytes read at that
time and does not lock the directory against concurrent edits. It is not a signature,
proof of authorship, contamination check or scientific validity assessment. Keep the
private key and manifest outside evaluated-system access even after verification.

For task index `i` starting at zero, encode `state-machine-v1:<seed>:<i>` as ASCII
using canonical decimal integers. SHAKE-256 supplies `9 + steps` bytes. The first
eight bytes, masked with `3`, define destination states in source-state order
`s0` through `s3`, with action `a` before `b`. Byte eight masked with `3` defines
the start state. Remaining bytes masked with `1` define actions (`0` is `a`).
This specifies deterministic sampling; it makes no claim of empirical task diversity
or scientifically independent sampling. JSON output uses sorted keys, indentation
of two spaces, ASCII escapes and a final newline.

The dataset ID includes seed, task count and step count. Task IDs are `task-<i>`;
dataset version and taxonomy version are `1`. Changes to sampling, rendering or
ground-truth semantics require a new generator version. Seeds are not secret once
shared and do not provide contamination resistance by themselves.

Direct state simulation and composition of whole-state transition maps must agree
for every generated answer before publication. Tests additionally parse rendered
prompts and use backward reachability, exercise a pinned example and grade generated
responses through the existing CLI. This validates software fixtures and deterministic
ground truth, not predictive validity or a model's general reasoning ability.

## Known limitations

Machines may contain self-loops, unreachable states or absorbing states. Some tasks
therefore admit shortcuts. Sampling is with replacement; duplicate prompts are
possible and counted without silently dropping tasks. Identical seeds share machine
tables and action prefixes across task-count/step settings. Distinct seeds can also
collide. Do not treat repeated trials, duplicate prompts or these related variants
as independent task instances for inference.

The format is English text only, with a single final-state answer and exact matching.
It has no calibrated difficulty, family-level sampling design, contamination audit,
human validation or measured ranking stability. Step count is an input parameter,
not evidence of difficulty. Template familiarity and shortcut exploitation remain
open research questions. Other generated environments and verifiers remain planned.
