# Mandatory standards

These requirements expand as the platform develops. Planned mechanisms are not
conformance evidence. Current tests cover only the mechanisms that exist.

| ID | Requirement | Current enforcement |
| --- | --- | --- |
| S001 | No source comments or authorship commentary | Review; automated scan pending |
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
| S020 | Preserve owner README text and MIT license | Review; automated checks pending |

CI and automated documentation/source conformance checks are the next engineering
task. Local unit tests do not constitute a completed CI deployment.
