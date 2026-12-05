# Contributing

Use Python 3.11 or newer. Read STANDARDS.md, SECURITY.md and METHODOLOGY.md before
changing evaluation behavior. Scheduled development first follows DEVELOPMENT.md.

Run `python -m unittest discover -v`. Install development dependencies with
`python -m pip install ".[dev]"`, then run `python -m mypy bencher`.
Keep production types strict, dependencies minimal, names expressive and source
free of comments. Put explanations and limitations in technical documentation.

The suite includes repository conformance checks requiring Git. Run them separately
with `python -m unittest tests.test_standards -v`. They protect the owner's README
text and GIF, MIT license, required document presence and comment-free Python source.
Update preservation expectations only for changes authorized by the owner.

Tests must challenge correct, incorrect, alternate and deliberately misleading
responses, missing data and boundaries. Passing software tests does not establish
scientific benchmark validity. Never fabricate results.

Format, taxonomy, grader and aggregation changes must identify compatibility effects
and update versions appropriately. Preserve reproducibility and privacy boundaries.
Execution contributions require isolation and explicit billing behavior before use.

Commit coherent tested changes with lowercase subjects of at most two words. Update
CHANGELOG.md and relevant documentation. Preserve the owner's README introduction
and final reviews exactly. Add no humor.
