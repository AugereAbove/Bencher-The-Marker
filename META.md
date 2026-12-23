# Dataset self-audit

Bencher Meta currently implements one structural check: exact repeated prompts
within a registered dataset. It reads no answer key, saved responses, model outputs
or credentials and makes no network requests.

```text
python -m bencher audit --dataset dataset.json --report audit.json
```

The dataset uses the existing bounded UTF-8 JSON parser, strict schema and packaged
taxonomy validation. The output must be a new path in an existing writable directory.
It uses exclusive report publication. Exit status is 0 when an audit report was
successfully written, including when duplicates were found, and 2 for input or
filesystem failure. Errors omit payloads and local paths. The source dataset is
not modified and tasks are not removed or relabeled.

The separate schema-1 report has `operation: dataset-audit`,
`check_version: exact-prompt-v1`, Bencher version, dataset identity and the SHA-256
hash of the exact input bytes. Its counts mean:

| Field | Meaning |
| --- | --- |
| `task_count` | All declared task records |
| `unique_prompt_count` | Distinct decoded prompt strings |
| `duplicate_group_count` | Prompt groups containing at least two tasks |
| `tasks_in_duplicate_groups` | All tasks belonging to those groups |
| `excess_duplicate_tasks` | Task count minus unique prompt count |
| `duplicate_prompt_groups` | Task IDs in each repeated-prompt group |

Groups and their task IDs are sorted for stable output. Grouping ignores task IDs
and capability labels; it compares prompt text exactly after JSON decoding. Different
JSON escaping of the same text compares equal. Case, whitespace and Unicode
normalization differences remain distinct. Raw prompts and individual prompt hashes
are omitted, but dataset/task labels and the dataset hash may still be sensitive.
Review reports before sharing, and keep audit findings outside evaluated-system inputs.

The same input bytes and Bencher version produce the same report. Different task
order or input formatting changes the dataset hash even if the groups are unchanged.
The hash binds the audited bytes; it does not authenticate their author or origin.

## Interpretation and limits

Repeated prompts warrant reviewing the sampling design before making an independence
assertion. They do not automatically determine effective sample size or the right
statistical adjustment. Unique prompts can still share templates, references, latent
task families or shortcuts. This check detects no semantic duplicates, contamination,
grader errors, difficulty imbalance or external dataset overlap.

`sampling_independence_verified` and `benchmark_validity_verified` are always `false`.
An empty finding list is not a validity certificate or official benchmark release
approval. The command does not change grading, denominators or interval settings.
Sampling units and any exclusions still require an explicit experimental design;
do not silently discard repeated items after seeing scores. Other Meta validation
responsibilities remain planned in ROADMAP.md.
