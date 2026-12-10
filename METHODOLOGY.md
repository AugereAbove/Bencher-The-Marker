# Evaluation methodology

## Current measurement

Bencher 0.1 evaluates saved text responses against explicit accepted strings using
`exact-match-v1`. Equality is case-sensitive and preserves whitespace and Unicode
code points. Alternate valid strings must be enumerated in the private answer key.
No language model judges or executed response code participate in grading.

A task is a dataset item. A trial is a repeated response to that same task.
Each task must have exactly the same set of trial identifiers. Missing responses,
unknown tasks, duplicate task/trial pairs, or mismatched dataset versions invalidate
the run instead of silently changing its denominator. Failures to produce a response
are not currently represented; do not omit failed attempts to improve reported scores.

The descriptive primary score is the arithmetic mean of per-task accuracies over
the supplied trials. Reports retain per-task and per-trial counts. Repeated trials
never increase the reported number of task instances. Task identifiers do not prove
statistical independence; near-duplicates and common templates can remain dependent.

## Conditional uncertainty

By default, no confidence intervals are computed. An explicit independence assertion
enables 95% Wilson score intervals separately within each trial, treating task outcomes
as independent Bernoulli observations sampled from a common target population. The
assertion is recorded, not verified. These intervals are approximate, unadjusted for
multiple comparisons, and do not describe uncertainty over training runs, model
versions or correlated task families. There is no pooled interval over repeated trials.

The implementation follows the formula in the
[NIST confidence interval reference](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm).
Tests include the published 26/200 example, boundary counts, complementary proportions
and invalid inputs. Statistical test selection must depend on experimental design;
[Dror et al. (2018)](https://aclanthology.org/P18-1128/) is an initial research reference
for the planned comparison subsystem. Bencher currently performs no significance
tests, ranking, power analysis, hierarchical bootstrap, IRT or superiority claims.

## Validity and provenance

Saved-response system and condition identifiers are user declarations, not verified
model identities or equivalent experimental settings. A response file cannot prove
which model generated its text, what tools were used, or whether answers leaked.
Optional condition manifests record separate model and harness labels/revisions,
declared execution location, tool permissions and token/time budgets. Reports bind
the manifest to the response labels and include its input hash. These are unverified
declarations, not measurements or enforced controls. Matching condition labels do
not establish equivalence; unknown budgets/revisions remain missing provenance.
Token-budget comparability also depends on the system's tokenizer. See PROTOCOL.md.

Exact matching measures agreement with an answer key; it does not establish construct
validity, broad intelligence, grader completeness or absence of contamination.

The bundled examples exercise software behavior and are not an official benchmark.
No official evaluation or release has passed independent scientific validation.
Future release gates must include grader challenge cases, construct and predictive
validity evidence, contamination analysis, sampling review, difficulty calibration,
reproducibility checks and ranking sensitivity. See COVERAGE.md and ROADMAP.md.
