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

`system_id` and `condition_id` are unverified labels, not authentication, model
discovery or experimental-condition manifests. Do not compare conditions as equivalent
solely because their labels match. Structured condition manifests remain planned.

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
