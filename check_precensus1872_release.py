"""Verify the separately admitted exact pre-census cohort; never publish."""
import argparse
from pathlib import Path
import sys
from check_release import (ROOT, CORE, PRECENSUS_TAG, PRECENSUS_RECORD, ASSETS,
                           expected_index, check_core, read_pin, digest)

REGISTRY_SHA = "8085dec9c895d4a8e101cc07fb8090ca5723a56ee19ddcfa44a2a401a4d128cb"
PINNED = {
    "manifest.json": PRECENSUS_RECORD["manifest_sha256"],
    "facts.json": "6b6daa6ed282e7278aad215f45ebd96195befa89ec6a64aa807980b16c16b528",
    "facts.csv.gz": "860fd742b32b871bf1f8371eb6ef7f45b84dacb7c73dfb8b8b6ba11ab52d536b",
    "facts.parquet": "96ad3faf62d5e8f94dbbed238096aa583b349591401128fbba33749c941583d9",
}


def verify(root=ROOT, bundle=None):
    from nihonmetrics import precensus1872_publication as cp, publication as p
    root = Path(root)
    bundle = Path(bundle) if bundle else root/"releases"/PRECENSUS_TAG
    if read_pin(root/"core-revision.txt") != CORE:
        raise ValueError("Unapproved core revision")
    if p.canonical((root/"release-index.json").read_bytes()) != expected_index():
        raise ValueError("Changed release index")
    if bundle.resolve()!=bundle.absolute() or not bundle.is_dir() or {x.name for x in bundle.iterdir()}!={"registry.json","release"}:
        raise ValueError("Unexpected or unsafe pre-census bundle")
    registry=(bundle/"registry.json").read_bytes()
    if digest(registry)!=REGISTRY_SHA or p.canonical(registry)!=PRECENSUS_RECORD:
        raise ValueError("Changed reviewed pre-census registry")
    result=cp.validate_local(bundle,PRECENSUS_RECORD["dataset_id"],PRECENSUS_RECORD["version"])
    for name in ASSETS:
        if digest((bundle/"release"/name).read_bytes())!=PINNED[name]:
            raise ValueError("Changed exact reviewed artifact: "+name)
    if (not result.publication or len(result.facts)!=48 or len(result.display)!=12
            or {d["language"] for d in result.display}!={"en","ja"}
            or tuple(r["period_id"] for r in result.facts)!=tuple(map(str,range(1872,1920)))
            or tuple(r["reference_date"] for r in result.facts)!=("1872-03-08",)+tuple(f"{year}-01-01" for year in range(1873,1920))
            or any(r["precision_persons"]!=1000 or r["geography_code"]!="JP-PROPER-PRECENSUS" for r in result.facts)
            or tuple(b["period_id"] for b in result.boundaries)!=("1872","1873","1899")
            or result.comparison_policy!=cp.POLICY or result.selection_policy!=cp.SELECTION_POLICY
            or result.language_policy!=cp.LANGUAGE_POLICY or list(result.scope_partitions)!=cp.partitions()):
        raise ValueError("Unexpected pre-census admitted scope")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core",type=Path,required=True)
    args=parser.parse_args()
    try:
        check_core(args.core, read_pin(ROOT/"core-revision.txt"))
        sys.path.insert(0,str(args.core.resolve()))
        result=verify()
        print(f"Verified pre-census {len(result.facts)} admitted observations, manifest {result.manifest_sha256}, "
              f"{len(result.display)} EN/JA reviews, three explicit reference/methodology boundaries; no upload by verifier.")
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
