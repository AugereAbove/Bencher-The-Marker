# Mandatory standards

These requirements expand as the platform develops. Planned mechanisms are not
conformance evidence. Current tests cover only the mechanisms that exist.

| ID | Requirement | Current enforcement |
| --- | --- | --- |
| S001 | No source comments or authorship commentary | Token-based Python comment scan in standards tests; authorship wording reviewed |
| S002 | Production package passes strict typing | `python -m mypy bencher` |
| S003 | Reject unknown schema versions and fields | Protocol tests |
| S004 | Reject duplicate identifiers and JSON keys | Protocol tests |
| S005 | Reject missing tasks and unbalanced trials | Core tests |
| S006 | Treat response content as data | Adversarial-response tests |
| S007 | Validate correct, incorrect and alternate answers | Grader tests |
| S008 | Repeated trials never inflate task counts | Statistics tests |
| S009 | Record confidence interval assumptions | Statistics and CLI tests |
| S010 | Omit raw prompts, responses and answers from reports | CLI leakage tests |
| S011 | Preserve input hashes and deterministic report identity | CLI provenance tests |
| S012 | Never overwrite existing report destinations | CLI publication tests |
| S013 | Normal errors must not expose payloads or paths | CLI error tests |
| S014 | Skipped sessions change only external state | Gate tests; invocation requires `-B` |
| S015 | Stop at 27 working sessions; no manufactured commits | Cap tests and review |
| S016 | Separate implemented features from plans | Documentation review |
| S017 | Verify official provider docs before implementation | Future adapter requirement |
| S018 | Never silently switch billing paths | Future adapter requirement |
| S019 | Official releases require independent validation | No official benchmark released |
| S020 | Preserve owner README text and MIT license | Standards tests pin introduction, final reviews, uploaded GIF and normalized license |
| S021 | Required technical documents exist and are nonempty | Standards tests; technical accuracy still requires review |
| S022 | Verify packaged installation independently of checkout imports | CI builds a wheel and runs `tools/wheel_smoke.py` in a temporary environment |
| S023 | Enforce documented input bounds, field types and alignment | Input-contract tests cover inclusive byte/list limits, nested fields and repeated trials |
| S024 | Bind optional condition provenance without asserting verified execution | Condition/CLI tests enforce identities, strict fields, budget rules, input hashes and unverified flags |
| S025 | Retain declared failed attempts and distinguish completion from correctness | Attempt/CLI tests require plan completeness, status/output validity, unchanged denominators and separate completion statistics |
| S026 | Metadata discovery must not trigger inference or imply execution authorization | Ollama HTTP-fixture tests cover GET-only metadata, loopback restrictions, redirects/proxies, bounds, sanitized errors and unverified billing |
| S027 | Treat inspected capabilities and routing metadata as unverified provider claims | Inspection fixtures distinguish absent/empty capabilities, validate bounds, prohibit inference/fallbacks and omit private provider fields |
| S028 | Report inputs must reproduce the supplied evaluation before publication | Report tests reject inconsistent scores, identities, dataset content, statuses and trial plans; valid serialization changes retain their actual byte hashes |
| S029 | Decoded JSON strings must contain only Unicode scalar values | Protocol tests exhaust unpaired surrogate code points, nested keys/values and valid pair boundaries; CLI tests require sanitized rejection |
| S030 | Generated tasks require reproducible provenance, separate keys and independently checked ground truth | Forge fixtures compare simulation/composition with backward solving of rendered prompts, pin a known machine, verify byte hashes and exercise grading/publication failures |
| S031 | Forge bundle verification must reproduce data and metadata without modifying the bundle | Verification fixtures reject altered keys/hashes, invalid manifests, missing/oversized files and unsupported versions; CLI checks sanitize errors and create no outputs |
| S032 | Dataset audits must bind the input bytes and disclose the limits of exact-repeat findings | Meta tests cover counts, cross-label groups, exact text semantics, deterministic ordering, input hashes, unverified flags, private-content omission and exclusive CLI publication |
| S033 | Exact grading must avoid rescanning all alternatives for every response under normal hash behavior | Lookup tests count equality operations, exercise collisions and maximum accepted lists, and compare exact text/failure semantics against tuple membership |
| S034 | Wilson calculations must handle representable confidence boundaries without invalid quantiles | Numerical fixtures use an independent erfc quantile search and decimal score roots, with finite ordered bounds, complement symmetry and exact boundary endpoints |
| S035 | Multiple-comparison adjustment must preserve the declared family and hypothesis ordering | Holm tests compare small families against closed testing and check ties, permutations, bounds and rejection of missing/non-finite values |
| S036 | Binary forecast scoring must preserve explicit event semantics and reject incomplete pairs | Brier tests compare published and rational references, check complement/order invariance and bounds, and reject missing, non-finite, misaligned or coerced inputs |
| S037 | Exact paired-test utilities must disclose sampling assumptions and numerical limits | McNemar tests compare exhaustive discordant-direction assignments and check hand calculations, symmetry, count limits and large-count overflow/underflow behavior |
| S038 | Paired summaries must reject incompatible declarations and retain all matched attempts | Comparison tests cover pair alignment, dataset/condition/plan mismatches, failures, task counts, directional deltas and unverified provenance flags |

Run the conformance checks with `python -m unittest tests.test_standards -v` or the
full test suite. The comment scan covers tracked and non-ignored untracked Python
files reported by Git; it distinguishes comment tokens from hashes in string data.
These repository checks require Git and a source checkout. README text comparisons
and license hashing normalize line endings; GIF hashing preserves the original bytes.
Deliberate owner-approved changes require updating the corresponding expectations.

The `ci` workflow runs tests, strict typing and wheel installation checks on Ubuntu
and Windows with Python 3.11 and 3.14. Inspect actual workflow results before claiming
those configurations passed. Document presence does not establish scientific or
technical correctness. See CONTRIBUTING.md for local packaging verification.
