"""Verify the separately admitted exact census-base cohort; never publish."""
import argparse
from pathlib import Path
import sys
from check_release import (ROOT, CORE, CENSUSBASE_TAG, CENSUSBASE_RECORD, ASSETS,
                           expected_index, check_core, read_pin, digest)

REGISTRY_SHA = "f12d1e912d5574bb55fe157089e0209ee636f2045747f0921df761285ab6c46b"
PINNED = {
    "manifest.json": CENSUSBASE_RECORD["manifest_sha256"],
    "facts.json": "aa9f1b11c7fc165f258b4fc7b0c7baf483ae55516d1c0d31aa9470bcb4a3ae13",
    "facts.csv.gz": "4899739ca01700587a03419d743b6310e45ca0eb666ee3470b4b78a95252b2c0",
    "facts.parquet": "4cbdcd1dbc376eb993690ae835cd71653b3575f9d1ab239a015ed73fdc4c90d8",
}


def verify(root=ROOT, bundle=None):
    from nihonmetrics import censusbase2025_publication as cp, publication as p
    root = Path(root)
    bundle = Path(bundle) if bundle else root/"releases"/CENSUSBASE_TAG
    if read_pin(root/"core-revision.txt") != CORE:
        raise ValueError("Unapproved core revision")
    if p.canonical((root/"release-index.json").read_bytes()) != expected_index():
        raise ValueError("Changed release index")
    if bundle.resolve()!=bundle.absolute() or not bundle.is_dir() or {x.name for x in bundle.iterdir()}!={"registry.json","release"}:
        raise ValueError("Unexpected or unsafe census-base bundle")
    registry=(bundle/"registry.json").read_bytes()
    if digest(registry)!=REGISTRY_SHA or p.canonical(registry)!=CENSUSBASE_RECORD:
        raise ValueError("Changed reviewed census-base registry")
    result=cp.validate_local(bundle,CENSUSBASE_RECORD["dataset_id"],CENSUSBASE_RECORD["version"])
    for name in ASSETS:
        if digest((bundle/"release"/name).read_bytes())!=PINNED[name]:
            raise ValueError("Changed exact reviewed artifact: "+name)
    if (not result.publication or len(result.facts)!=1 or len(result.display)!=12
            or {d["language"] for d in result.display}!={"en","ja"}
            or tuple(r["period_id"] for r in result.facts)!=("2025",)
            or result.facts[0]["reference_date"]!="2025-10-01"
            or result.facts[0]["precision_persons"]!=1000
            or result.facts[0]["observation_type"]!="rounded_final_census_base_benchmark"
            or len(result.boundaries)!=1 or result.comparison_policy!=cp.POLICY):
        raise ValueError("Unexpected census-base admitted scope")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core",type=Path,required=True)
    args=parser.parse_args()
    try:
        check_core(args.core, read_pin(ROOT/"core-revision.txt"))
        sys.path.insert(0,str(args.core.resolve()))
        result=verify()
        print(f"Verified census-base {len(result.facts)} admitted observations, manifest {result.manifest_sha256}, "
              f"{len(result.display)} EN/JA reviews, one distinct census-base boundary; no upload by verifier.")
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
