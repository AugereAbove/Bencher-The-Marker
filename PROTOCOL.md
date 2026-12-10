# Saved-response input protocol

This document describes the implemented schema version `1`. The executable
validators are `bencher.protocol` and `bencher.taxonomy`; no separate JSON Schema
validator or format migration command is implemented. See README.md for a complete
three-file example and CLI commands.

## Common rules

Inputs are UTF-8 JSON files without a byte-order mark. Every record must contain
exactly the fields listed below: all are required, and unknown fields are rejected
at every object level. Duplicate JSON keys, including equivalent escaped keys,
are rejected at any nesting depth. Non-finite numbers and malformed JSON are rejected.

Each file may contain at most 16 MiB (16,777,216 bytes), including whitespace and
JSON escaping. Each task, answer, response or accepted-answer list must contain
between 1 and 100,000 elements inclusive. The byte limit can impose a smaller
practical item count. These limits do not establish operating-system resource isolation.

An **identifier** is a string of 1–128 ASCII characters drawn from `A-Z`, `a-z`,
`0-9`, `.`, `_` and `-`. Identifiers are case-sensitive, are not trimmed and are
never interpreted as filesystem paths. Version identifiers are strings, not numbers.
`schema_version` is specifically the JSON integer `1`; `true`, `1.0` and `"1"`
are invalid. New formats require an explicit compatibility decision.

## Dataset

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | Integer `1` | Dataset record format |
| `id` | Identifier | Dataset identity |
| `version` | Identifier | Dataset revision |
| `taxonomy_version` | Identifier | Capability vocabulary revision |
| `tasks` | Nonempty list of task objects | Evaluation items |

Each task has exactly these fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | Identifier | Unique within the dataset |
| `prompt` | String containing a non-whitespace character | Prompt text, preserved exactly |
| `capability` | Identifier | Declared capability annotation |

The CLI accepts taxonomy version `"1"` and capability identifiers present in
`bencher/taxonomy.json`, including parent capabilities. A parent annotation does
not establish child coverage. `parse_dataset` checks structure only;
`parse_registered_dataset` additionally checks the bundled taxonomy. An annotation
does not prove construct validity.

## Private answer key

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | Integer `1` | Key record format |
| `dataset_id` | Identifier | Exact match for dataset `id` |
| `dataset_version` | Identifier | Exact match for dataset `version` |
| `answers` | Nonempty list of answer objects | One answer record per task |

Each answer has exactly `task_id` (an identifier) and `accepted` (a nonempty list
of distinct strings). Task identifiers must be unique in the key. During evaluation,
the key must cover exactly the dataset tasks; missing and extra entries invalidate
the run. Multiple valid answers belong in one task's `accepted` list.

Empty accepted strings are permitted: `[""]` explicitly accepts an empty response,
while `[]` is invalid. No whitespace, case or Unicode normalization is applied.
For example, `"4"`, `" 4"`, `"4 "` and `"four"` are distinct alternatives. The
grader performs complete string equality; it does not search for an answer inside
additional prose. Keep production keys outside public repositories and model inputs.

## Saved responses

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | Integer `1` | Response record format |
| `dataset_id` | Identifier | Exact match for dataset `id` |
| `dataset_version` | Identifier | Exact match for dataset `version` |
| `system_id` | Identifier | User-declared system label |
| `condition_id` | Identifier | User-declared condition label |
| `responses` | Nonempty list of response objects | Task/trial outputs |

Each response has exactly `task_id` (an identifier), `trial` (a nonnegative JSON
integer) and `output` (a string, including the empty string). Boolean, fractional,
null or string trial values are invalid. Trial identifiers need not start at zero
or be contiguous. The same task/trial pair may appear only once.

Every task must have exactly the same nonempty set of trial identifiers. Input
order is irrelevant; scores are emitted in task-identifier and trial order. Extra
or missing tasks and uneven trial sets invalidate the entire evaluation. A task
instance and a repeated trial are separate concepts; see METHODOLOGY.md.

`system_id` and `condition_id` are unverified labels, not authentication or model
discovery. An optional condition manifest can record additional declarations, as
described below. Matching labels never establish experimental equivalence.

## Optional condition manifest

Pass a separate UTF-8 JSON file through `evaluate --conditions conditions.json`.
It uses schema version `1`, the same file byte limit, and strict required fields.
The manifest's `id` must match the responses' `condition_id`; its `system_id` must
match the responses' `system_id`. Mismatches invalidate the run before publication.

```json
{
  "schema_version": 1,
  "id": "unverified",
  "system_id": "example",
  "model_id": "custom-model",
  "model_revision": null,
  "harness_id": "custom-harness",
  "harness_revision": "1",
  "execution_location": "local",
  "tool_permissions": ["calculator", "read-files"],
  "budgets": {
    "context_tokens": 4096,
    "reasoning_tokens": 0,
    "output_tokens": 256,
    "time_limit_ms": 30000
  }
}
```

All fields shown are required. The four component identity/revision fields use
identifiers, with `null` permitted for either revision when unknown. Component IDs
are shareable logical labels rather than endpoint URLs or provider model paths.
`execution_location` is one of `local`, `cloud`, `hybrid` or `unknown`, describing
the declared original execution, not the location of this saved-response grading.

`tool_permissions` is a list of distinct identifiers, from zero to 100,000 items.
An empty list declares no permitted tools; the parser sorts permissions for reporting.
The names are labels, not installed tools or enforced permission policies.

`budgets` has exactly the four fields shown. Each is a positive JSON integer or
`null`, except `reasoning_tokens`, which also accepts zero for disabled reasoning.
Booleans, floating-point values and numeric strings are invalid. `null` means
unknown or unrecorded, not unlimited. Token limits refer to the evaluated system's
tokenization; time is in milliseconds. These declarations describe per-task/trial
limits supplied by the user, not measured usage. Hardware/compute allocation, billing,
sampling parameters, languages and conversation settings are not represented yet.

Supplying the manifest produces **evaluation report schema version 2**, including
`condition_manifest` and `provenance.conditions_sha256`. The original bytes determine
the SHA-256 hash, including whitespace. The manifest participates in report identity,
so changing a budget changes the report ID even if the labels and scores match.
With no manifest, evaluation reports retain schema version `1` and their prior shape.
Coverage reports are unchanged. Consumers must check the report schema version.

`conditions_verified` and `identity_verified` remain `false`. Bencher does not
authenticate model identity, enforce budgets/permissions, verify how responses were
produced, or grant billing authorization from these declarations. Unknown revisions
or budgets do not establish matching conditions. Token counts across different
tokenizers are not interchangeable. No automatic equivalence or comparison test is
implemented. Treat manifests as provenance declarations requiring independent evidence.
All manifest fields are included in the report: use labels safe for its audience.

## Failure behavior and privacy

The CLI validates the inputs and their alignment before creating a report. Normal
validation failures return exit code `2` with a fixed message; malformed payloads
and private paths are not printed. The Python parsers raise `ProtocolError` for
invalid inputs. Callers must use the parsers before passing records to the core;
direct dataclass construction does not perform equivalent validation.

There is currently no response status or execution-failure field. An omitted attempt
invalidates the run when it breaks coverage; an empty output is ordinary response
text, not a timeout or transport-failure marker. Do not discard failed attempts or
replace failures with empty text to obtain an apparently complete evaluation.
Explicit failure accounting is tracked in COVERAGE.md as C002.

Reports omit prompts, raw outputs and accepted-answer text, but retain identifiers,
item scores and input hashes. Identifiers must be safe to share with the report's
audience. Hashes do not prove model identity, confidentiality or authenticity.
