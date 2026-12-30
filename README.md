# NihonMetrics — demographics

Independent public-interest project; not an official government service.
This domain will hold independently versioned, approved aggregate demographic
releases. **Bootstrap only: zero approved or published datasets.**

Scope is tracked by [core issue #16](https://github.com/nihonmetrics/nihonmetrics/issues/16).
The first candidate is national October 1 Population Estimates, with every
verifiably available historical period at source grain. Exact source files,
rights, geographic and population definitions, revisions, overlap and gaps,
mapping and release artifacts remain to be audited. No data are acquired by CI.

## Reproducible checks

The mandatory GitHub Actions job is `data-checks` for PRs and pushes to
`main`. It checks the disabled release index, runs domain bootstrap tests,
checks out the public [shared core](https://github.com/nihonmetrics/nihonmetrics)
at the full immutable commit in `core-revision.txt`, checks its exact
clean Git revision, and runs its regression and synthetic fixture gates.
No secret, write token, API key, paid service or live data fetch is needed.

Local Python 3.12, from the repository root:

```sh
python3 check_bootstrap.py
python3 -m unittest discover -s tests
git clone https://github.com/nihonmetrics/nihonmetrics.git .core
git -C .core checkout --detach "$(cat core-revision.txt)"
python3 check_bootstrap.py --core .core
python3 -m pip install -r .core/requirements.txt
(cd .core && python3 -m unittest discover -s tests)
```

Run the shared synthetic CLI fixtures listed in the CI workflow from
`.core`. Keep the core pin fixed; update only via reviewed PR.
Do not place source snapshots or output artifacts in Git until exact rights
and quality are cleared. The bootstrap index is deliberately not a domain
release manifest. Real and multi-source releases require an explicit reviewed
extension of the shared synthetic-only contracts and human rights review;
neither a successful bootstrap nor a source URL grants publication approval.

Original software is [Apache-2.0](LICENSE). Data are governed by their
source-specific rights, exceptions and attribution; see [NOTICE](NOTICE).
