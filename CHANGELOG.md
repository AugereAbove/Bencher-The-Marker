# Changelog

## 0.1.0 — Unreleased

- Added versioned datasets, separate answer keys and saved-response records.
- Added exact grading, complete task alignment and balanced trial validation.
- Added per-task/trial summaries and conditional per-trial Wilson intervals.
- Added reproducible reports with input hashes and sanitized operational errors.
- Added versioned capability annotations and hierarchical coverage counts.
- Added an external randomized session gate and development documentation.
- Added automated source-comment, required-document, README/GIF and license checks.
- Added CI for tests, strict typing and isolated wheel installation checks on Ubuntu
  and Windows with Python 3.11 and 3.14.
- Documented the saved-response input contract and added validation-boundary tests.
- Added optional declared condition manifests, identity binding and hashed provenance
  in evaluation report schema 2; evaluations without manifests retain report schema 1.
- Added response schema 2 with declared trials and explicit failed attempts, producing
  report schema 3 with status counts, completion rate and completed-response accuracy.
- Added read-only Ollama version/model discovery with loopback-only transport,
  response bounds, disabled proxies/redirects and explicit unverified execution status.
- Added targeted Ollama advertised-capability inspection and remote-routing indicators,
  with unverified claims and private provider fields excluded from reports.
- Required report input bytes to reproduce the supplied evaluation, preventing
  inconsistent hashes and scores through direct reporting API calls.
- Rejected unpaired Unicode surrogates in decoded JSON strings and keys while
  preserving valid escaped pairs and exact text semantics.
- Added seeded state-machine task generation with separate answer keys, regeneration
  manifests, solver cross-checks and independently solved end-to-end fixtures.
- Added read-only Forge bundle verification against regenerated data, keys and
  complete manifest metadata, with bounded inputs and sanitized CLI errors.
- Added Meta dataset audits for exact repeated prompts, with task-ID groups,
  descriptive counts and input hashes while omitting prompt text.
- Indexed accepted alternatives once per task during grading to avoid repeated
  linear scans, preserving exact-match and failed-attempt semantics.
- Stabilized Wilson quantiles near confidence one and made all-failure/all-pass
  boundary endpoints exact, with independent numerical reference tests.
- Added an SDK Holm p-value adjustment utility with explicit bounded families,
  original ordering and closed-testing reference fixtures.
- Added SDK binary Brier scoring with strict probability/outcome pairing and
  published-example and exact-rational reference tests.
- Added exact conditional McNemar p-values for bounded discordant-pair counts,
  with exhaustive small-sample reference tests and explicit numerical limits.
- Added SDK descriptive paired evaluation summaries with task/trial alignment,
  retained failures, task-averaged differences and unverified provenance flags.

Provider execution, sandboxed harnesses, validated generated benchmarks, comparative statistics,
Studio and official benchmark validation remain planned.
