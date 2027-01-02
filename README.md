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

## Distinct historical cohort

The separately reviewed `population-history-ja-corrected-v1` bundle
covers exactly 25 national all-age, both-sex October 1 observations
for 2000–2024, drawn from a single April 14, 2025 published historical
vintage. Five census benchmarks and ten transition boundaries remain
explicit. This does not replace or splice the original annual-edition
v1 release; no automatic comparisons or joins are approved.
[Version-pinned historical release](https://github.com/nihonmetrics/demographics/releases/tag/population-history-ja-corrected-v1)
is available only after protected main publication and readback succeed.
Manifest SHA-256:
`e4574a805903e5a25989a135787528cf68d3a0c5abd1b3ff7cf246cd02d888fc`.
Only EN/JA reviewed display payloads; ZH/KO remain draft.
Earlier 1920–1999 and 2025+ are not included and require separate #16 review.

Source: Statistics Bureau of Japan,
[Population Estimates as of October 1, 2024, Summary, Table 2, printed p.2](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2),
published April 14, 2025. [Statistics Bureau reuse policy](https://www.stat.go.jp/info/riyou.html).
Processed by NihonMetrics: selected factual population cells; converted
integer thousand persons to persons, preserving precision of 1,000
persons; no added precision, inference, interpolation, or other columns.
Exact attribution, source edition, snapshot hashes, methodology and
comparison policy are in manifest.json. [Owner C and EN/JA D attestation](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8275856089).
No raw PDF, terms snapshots, other years or source-wide license clearance.

## Attribution — original annual-edition v1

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

For the new historical profile the required read-only CI checks both
bundles with the exact shared core revision. On protected main only,
after mandatory data-checks and original immutable v1 verification,
a separate historical job creates a new draft for the exact checked
commit. It verifies identity, source attribution, expected four files,
hashes and downloaded bytes using the draft asset IDs (with GitHub's
temporary untagged URLs), repeats validation immediately before publication,
then independently downloads all four public versioned assets and checks
native immutability and the exact tag target. Existing drafts stop for
inspection; published releases are only verified, never rewritten.
It does not use the prior v1 recovery mechanism for the new version.

Local Python 3.12 (requires the pinned public core checkout):
```sh
git clone https://github.com/nihonmetrics/nihonmetrics.git .core
git -C .core checkout --detach "$(cat core-revision.txt)"
python3 -m pip install -r .core/requirements.txt
python3 check_release.py --core .core
python3 check_historical_release.py --core .core
PYTHONPATH=.core python3 -m unittest discover -s tests
```

The website integration is separate (#12): use the exact registry and
public manifest digest, display only validated EN/JA labels, render
chart and table from facts.json, with CSV.gz and Parquet from the same
immutable release. Never treat draft ZH/KO as reviewed or fetch latest.

## Separate 2025 Census-base release

The exact annual October 1, 2025 Table 1 point (e-Stat 000040526742,
released November 20, 2026) is a distinct edition at
[population-censusbase-2025-v1](https://github.com/nihonmetrics/demographics/releases/tag/population-censusbase-2025-v1).
Original source precision is 1,000 persons; it is not an exact Census
enumeration or a 2020-base monthly/provisional estimate. No cross-edition
joins or comparisons; single-point presentation only. The December 2026
intercensal correction announcement is a notice, not a released revision.
The exact manifest defines attribution, provenance, rights and EN/JA
reviewed display targets with ZH/KO fallback notice.

The domain verifies all three distinct bundles against the exact core
revision and the unchanged source/review gates. After protected main
data-checks and verification of the previous immutable releases, the new
job verifies the new draft twice by actual asset bytes, publishes the
exact version, and independently redownloads and revalidates all four
public assets plus immutable release/tag identity. Existing drafts stop;
published versions are never replaced. The website is intentionally
unchanged pending independent verification.

Local additional check:
`python3 check_censusbase2025_release.py --core .core`.


## Separate 1872–1919 pre-census edition

[population-precensus-1872-v1](https://github.com/nihonmetrics/demographics/releases/tag/population-precensus-1872-v1)
is the exact separately admitted 48-cell Japanese-national population
estimate series for historical Japan proper (territorial equivalence has
not been established). It is **not** a modern all-person population series.
Source: Statistics Bureau of Japan, Japan Statistical Yearbook 2027, 76th
edition, [Table 2-1A workbook](https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx),
November 20, 2026; [source-specific reuse policy](https://www.stat.go.jp/info/riyou.html).
Processed by NihonMetrics: 48 selected cells C13:C37, C54:C76, scaled
from thousand persons to persons with original precision retained.
1872 lunar January-end corresponds to March 8; solar January 1 from
1873; explicit 1899 reconstruction-method boundary. 1920 Jan 1 and sex
cells were QA diagnostics only. No cross-series/edition or automatic
comparison, joins, interpolation, or derived growth. EN/JA review only;
ZH/KO fall back honestly. Manifest SHA-256:
`4e3eedbe572e79a36562380f56df69922ef11034a5e09a2a2f75fe0ae5fe6d30`.
[Owner C/D transcription](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8301418903).

The fourth edition is public only when the protected main publication job
verifies two actual draft readbacks, publishes, verifies native release
immutability and exact tag, and redownloads all four versioned assets
against the shared admission gate. The previous three editions are preserved
and rechecked. No automatic draft recovery or mutation. Local:
`python3 check_precensus1872_release.py --core .core`. Website integration is
separate; 1920–1971 and 1972–1999 remain distinct held scopes.
