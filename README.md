# NihonMetrics — demographics

Independent public-interest project, not an official government service.

The initial release profile covers the four exact annual national
all-age, both-sex October 1 Population Estimates observations for
2021–2024. No other historical years or 2025 are part of this version.
The historical scope remains open at [core #16](https://github.com/nihonmetrics/nihonmetrics/issues/16).
Release integrity is tracked at [core #13](https://github.com/nihonmetrics/nihonmetrics/issues/13).

**Exact version:** `population-totals-v1`, data version 1.
The [version-pinned release](https://github.com/nihonmetrics/demographics/releases/tag/population-totals-v1)
is available only after the protected main release job succeeds.
The index identifies admitted candidate bytes, not a claim that GitHub
publication completed. Consumers must verify the actual immutable release
and checksums. Manifest digest:
`89a4ba80bd3db5cbb3780109971a1a16b2de1e7f3fcd5317390d5b62b79646a4`.

## Attribution

Source: Statistics Bureau of Japan, Population Estimates, Table 1,
e-Stat original annual [2021](https://www.e-stat.go.jp/stat-search/files?stat_infid=000032191042),
[2022](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040045487),
[2023](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040166025),
[2024](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040268910)
editions. Processed by NihonMetrics: selected factual numeric cells
scaled from thousand persons to persons with original 1,000-person
precision, no new rounding or inference. Exact terms, attribution,
selected locators, revisions and provenance are in the pinned manifest.
[e-Stat terms](https://www.e-stat.go.jp/en/terms-of-use);
[Statistics Bureau policy](https://www.stat.go.jp/info/riyou.html).
Original software only is [Apache-2.0](LICENSE). See [NOTICE](NOTICE).

## Reproducible checks and release boundary

GitHub's repository-level **Enable release immutability** must be enabled
and independently verified before this release PR is merged. This native
setting locks the tag and assets after publication. Do not replace tags,
assets or draft files, bypass branch protection, or change permissions.

The mandatory `data-checks` job remains read-only for PR and main push.
It pins the exact clean shared core revision, calls the real public gate
(current rights, exact quality and EN/JA review, semantics, hashes and
three-format byte parity) and runs domain and shared core tests. Candidate
bytes are the exact reviewed four-file small bundle, not raw sources.
The index migrated from bootstrap-only to the admitted domain profile;
the old bootstrap reader and its negative fixture tests are retained.
A separate job runs **only on the actual protected main push** after its
data-checks passes, using the ephemeral repository-scoped Actions token
for release publication only. The original protected-main run
(53064465575) created draft 505986089 with exactly the approved assets but
stopped before publishing because GitHub uses temporary untagged draft
URLs. Recovery is restricted to that inspected draft, its original
checked commit, exact asset IDs and attribution, and the immediate
protected-main successor. The job revalidates and redownloads its bytes
by asset ID before publishing it without any upload or replacement. The
final immutable release must have exact versioned public URLs, native
immutability, tag, asset inventory, SHA-256 and actual redownloaded
three-format parity. Other drafts, conflicts or mismatches fail closed;
a published version is verified, never rewritten. No other account
access, paid infrastructure, source acquisition, private terms or
workbooks. If publication fails, stop and inspect; do not force-push,
delete, or clobber.

Local Python 3.12 (requires the pinned public core checkout):
```sh
git clone https://github.com/nihonmetrics/nihonmetrics.git .core
git -C .core checkout --detach "$(cat core-revision.txt)"
python3 -m pip install -r .core/requirements.txt
python3 check_release.py --core .core
PYTHONPATH=.core python3 -m unittest discover -s tests
```

The website integration is separate (#12): use the exact registry and
public manifest digest, display only validated EN/JA labels, render
chart and table from facts.json, with CSV.gz and Parquet from the same
immutable release. Never treat draft ZH/KO as reviewed or fetch latest.
