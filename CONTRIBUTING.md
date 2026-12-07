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

The `ci` GitHub Actions workflow runs on pushes to `main`, pull requests targeting
`main`, and manual dispatch. Its matrix covers Ubuntu and Windows with Python 3.11
and 3.14. Each job runs the test suite, strict typing and installed-wheel verification.
It uses read-only repository permissions, disables persisted checkout credentials,
pins action revisions, and has a 15-minute timeout. It does not execute models,
publish packages or run the development-session gate.

To reproduce the packaging check, build into an empty wheel directory and run:

```text
python -m pip wheel . --no-deps --wheel-dir dist
python -I tools/wheel_smoke.py dist
```

The smoke check requires exactly one Bencher wheel, creates a temporary virtual
environment, installs that wheel without dependencies or package-index access, then
runs the console entry point and README evaluation/coverage examples outside the
checkout. It checks the bundled taxonomy and expected results. Building the wheel
may download build dependencies. CI status is evidence only for the actual runner
and Python versions shown in the run; it does not validate scientific claims.

Workflow configuration follows the official
[checkout v6 documentation](https://github.com/actions/checkout/tree/d23441a48e516b6c34aea4fa41551a30e30af803),
[setup-python v6 documentation](https://github.com/actions/setup-python/tree/ece7cb06caefa5fff74198d8649806c4678c61a1)
and [GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).

Tests must challenge correct, incorrect, alternate and deliberately misleading
responses, missing data and boundaries. Passing software tests does not establish
scientific benchmark validity. Never fabricate results.

Format, taxonomy, grader and aggregation changes must identify compatibility effects
and update versions appropriately. Preserve reproducibility and privacy boundaries.
Execution contributions require isolation and explicit billing behavior before use.

Commit coherent tested changes with lowercase subjects of at most two words. Update
CHANGELOG.md and relevant documentation. Preserve the owner's README introduction
and final reviews exactly. Add no humor.
