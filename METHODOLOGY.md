# Evaluation methodology

## Current measurement

Bencher 0.1 evaluates saved text responses against explicit accepted strings using
`exact-match-v1`. Equality is case-sensitive and preserves whitespace and Unicode
code points. Alternate valid strings must be enumerated in the private answer key.
No language model judges or executed response code participate in grading.

A task is a dataset item. A trial is a repeated response to that same task.
Each task must have exactly the same set of trial identifiers. Missing responses,
unknown tasks, duplicate task/trial pairs, or mismatched dataset versions invalidate
the run instead of silently changing its denominator. Response schema `2` additionally
requires a declared trial plan and explicit `ok`, `error`, `timeout` or `cancelled`
records for every task/trial pair. A whole declared trial cannot be omitted. Schema
`1` remains supported but has no representation for execution failures.

The descriptive primary score is the arithmetic mean of per-task accuracies over
the supplied trials. Reports retain per-task and per-trial counts. Repeated trials
never increase the reported number of task instances. Task identifiers do not prove
statistical independence; near-duplicates and common templates can remain dependent.

For schema-2 attempts, `macro_task_accuracy` is a completion-adjusted pass rate: each
completed exact match scores one; every wrong answer or execution failure scores
zero. Compute each task's rate over all declared trials, then average the task rates.
Reports separately show completion rate and accuracy conditional on completed
responses. The latter is a micro-average over completed outputs, can be selection-biased
and is `null` if nothing completed. Failed attempts never match an accepted empty
string. An incorrect completed answer is not an execution failure.

For example, one correct completed response and three failures across two tasks and
two trials gives a primary rate of 0.25, completion rate 0.25 and completed-response
accuracy 1.0. This primary score combines system correctness and execution reliability;
it must not be presented as isolated model intelligence. Statuses and trial plans are
unverified input declarations. Immutable execution plans and retry histories remain
future work; a declaration alone cannot reveal an omitted trial removed from the plan.

## Conditional uncertainty

By default, no confidence intervals are computed. An explicit independence assertion
enables 95% Wilson score intervals separately within each trial, treating task outcomes
as independent Bernoulli observations sampled from a common target population. The
assertion is recorded, not verified. These intervals are approximate, unadjusted for
multiple comparisons, and do not describe uncertainty over training runs, model
versions or correlated task families. There is no pooled interval over repeated trials.
For explicit attempt records, these intervals concern the probability of a completed
correct result, including infrastructure failures in the denominator, not correctness
conditional on successful execution.

The implementation follows the formula in the
[NIST confidence interval reference](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm).
Tests include the published 26/200 example, boundary counts, complementary proportions
and invalid inputs. Statistical test selection must depend on experimental design;
[Dror et al. (2018)](https://aclanthology.org/P18-1128/) is an initial research reference
for the planned comparison subsystem. The SDK provides an exact conditional McNemar
p-value utility; the CLI does not apply significance tests or rank systems. Power
analysis, hierarchical bootstrap and IRT remain planned, and no superiority is claimed.

## Validity and provenance

The SDK `bencher.comparison.paired_summary(left, right)` accepts two valid Core
evaluations and returns descriptive paired results. Complete dataset records,
condition labels and declared trial plans must match. Scores are paired by task
ID and trial ID regardless of input order; missing, duplicate, empty, unbalanced
or mismatched pair sets are rejected. Both evaluations must cover every dataset task.

The result includes `both_pass`, `left_only`, `right_only`, `both_fail`, separate
failed-attempt counts, paired-attempt count, unique task count and per-task accuracy
deltas. Every failed attempt remains a non-pass. Each task delta averages
`left_pass - right_pass` over its matched trials; `macro_task_accuracy_delta` averages
those task deltas equally. Positive means higher observed accuracy on the left.
It is a descriptive difference, without uncertainty estimates or a practical
importance threshold. Repeated trials do not increase the unique task count.

`conditions_verified`, `identities_verified` and `grading_verified` remain `false`.
Matching labels do not establish equivalent budgets, harnesses or tool assistance.
Evaluation records do not bind answer-key provenance: the caller must establish
consistent grading and retain the original inputs and reports. The utility expects
valid evaluations from Core; direct dataclass construction must preserve score/status
invariants. It neither regrades inputs nor authenticates their origin.

No p-value is automatically calculated. In particular, aggregated task/trial
discordance counts are not necessarily independent pairs eligible for McNemar's
test. Define sampling units and dependence handling before inference. No comparison
CLI, report-loading workflow or comparative release approval gate is implemented.

The SDK `bencher.stats.mcnemar_exact(left_only, right_only)` returns the two-sided
exact conditional McNemar p-value. `left_only` counts matched observations where
the left system passed and the right failed; `right_only` counts the reverse.
Both must be nonnegative integers (not booleans), with at most 100,000 discordant
pairs in total. The utility returns `min(1, 2 * P[X <= min(b, c)])` for
`X ~ Binomial(b + c, 0.5)`, using integer binomial coefficients before final float
conversion. It uses no continuity correction or large-sample approximation.

For example, `mcnemar_exact(1, 7)` is `0.0703125`. Zero discordances return `1.0`,
which is not evidence of equivalence or adequate power. Extremely small exact
probabilities can round to `0.0` in the float return type; that is numerical
underflow, not an impossible event or infinitely strong evidence. No log-p-value,
effect size, confidence interval or automatic significance decision is returned.

Use only with genuinely matched binary observations and independent sampling units
across pairs. Repeated trials, related task families and unequal conditions require
an appropriate experimental design; do not treat all task/trial records as
independent pairs. The function cannot verify alignment, conditions, grader validity
or the supplied counts, and concordant-pair totals are not supplied. Specify the
comparison family and alpha before analysis and apply multiple-comparison handling
where applicable. Report effect sizes and uncertainty separately; a p-value does
not establish practical importance or model superiority.

The exact-binomial interpretation was checked against official
[statsmodels documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html)
on 2027-01-01. Tests compare against exhaustive equally likely discordant-direction
assignments for small counts. This SDK utility is not automatically applied to
evaluation reports; aligned comparison workflows remain planned.

The SDK `bencher.stats.binary_brier_score(probabilities, outcomes)` returns the
mean of `(p - y) ** 2` using the binary `[0, 1]` convention. Probabilities refer to
one explicitly defined positive event; outcomes must be booleans (`True` means
that event occurred). Both sequences must have the same length, from 1 to 100,000.
Probabilities must be finite numbers in `[0, 1]`; boolean probabilities, numeric
outcome codes, missing values and length mismatches are rejected rather than
coerced, clipped or dropped. The inputs are not modified.

For example, `binary_brier_score([0.1, 0.9, 0.8, 0.3], [False, True, True, False])`
is approximately `0.0375`, matching the official
[scikit-learn reference](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.brier_score_loss.html)
reviewed on 2026-12-30. This is the binary score, not the unscaled multiclass score.
Tests additionally compare small families with exact-rational calculations.

Lower values indicate better forecast accuracy on the same aligned observations,
event definition and scoring convention. This scalar does not isolate calibration,
provide uncertainty estimates or establish significant superiority. It applies
equal weight to each supplied observation; repeated trials or selective omission of
failures can change that weighting. Define forecast collection, event labels,
missing-attempt handling and sampling units before scoring. The API cannot verify
alignment or whether forecasts were recorded before outcomes were known. Forecast
file schemas, automatic collection, calibration curves and evaluation-report
integration remain planned; no probabilities are inferred from saved answer text.

The Python API `bencher.stats.holm_adjust(p_values)` implements Holm's step-down
family-wise adjustment for one explicitly supplied family. It accepts a sequence
of 1–100,000 finite numeric p-values in `[0, 1]`, rejects booleans and invalid or
missing values, and returns a tuple in original hypothesis order without mutating
the input. Family size is exactly the supplied sequence length. Values are sorted,
multiplied by the number of remaining hypotheses, made nondecreasing by cumulative
maxima and capped at one. Ties receive equal adjusted values.

For example, `holm_adjust([0.01, 0.04, 0.03, 0.002])` returns approximately
`(0.03, 0.06, 0.06, 0.008)`. Compare adjusted values to a prespecified family-wise
alpha; the utility does not choose alpha, run hypothesis tests or declare winners.
It is not applied automatically to reports or Wilson intervals. Raw p-values must
come from appropriate valid tests; adjustment cannot repair confounding, invalid
sampling or selectively omitted comparisons. Define the family before inspecting
results and retain hypothesis labels alongside the returned ordering. Missing tests
must be resolved by the experimental protocol, not silently dropped.

The method was checked against the official
[R p.adjust documentation](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html)
on 2026-12-28. Tests compare against closed Bonferroni testing over every nonempty
subset for small families, plus hand calculations, ties and ordering properties.
This verifies the adjustment utility, not the validity of any model comparison.

Wilson intervals use the lower-tail normal quantile by symmetry to avoid rounding
the upper-tail probability to one at extreme confidence levels. All-failure lower
bounds are exactly zero and all-pass upper bounds exactly one. Numerical tests
compare against an `erfc`-based quantile search and high-precision decimal roots of
the score quadratic. These checks cover arithmetic, not nominal coverage under an
invalid sampling design. The CLI still uses 95% intervals only with an explicit
independence assertion; arbitrary confidence is exposed through the Python API.
Numerical corrections may change final digits and therefore report IDs across
Bencher revisions; retain the software revision when reproducing reports.
The formula was rechecked against the
[NIST handbook](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm)
on 2026-12-26. No inference assumptions or interval method were changed.

`bencher audit` identifies exactly repeated dataset prompts and reports affected
task IDs without including prompt text. It supports reviewing sampling design;
absence of exact repeats does not establish independence, and findings do not
define an effective sample size or automatically change evaluation. See META.md.

Report construction reparses the supplied dataset, key and responses, checks the
registered taxonomy and recomputes the evaluation before hashing those bytes.
The supplied evaluation must match, including dataset content, identities, scores,
attempt statuses and trial plans. This establishes consistency with the reported
inputs, not their authenticity or historical origin. Different inputs producing the
same evaluation can still be accepted; hashes identify the actual supplied bytes.
This check repeats parsing and grading, adding time and memory overhead.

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
Forge's state-machine tasks likewise remain experimental software fixtures. Solver
agreement supports deterministic ground truth but does not establish construct
validity, calibrated difficulty or contamination resistance. Related seeded variants
and duplicate prompts must not be assumed independent; see FORGE.md and C017.
No official evaluation or release has passed independent scientific validation.
Future release gates must include grader challenge cases, construct and predictive
validity evidence, contamination analysis, sampling review, difficulty calibration,
reproducibility checks and ranking sensitivity. See COVERAGE.md and ROADMAP.md.
