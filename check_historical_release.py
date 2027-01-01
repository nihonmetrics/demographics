"""Verify the separately admitted exact historical cohort; never publish."""
import argparse
from pathlib import Path
import sys
from check_release import (ROOT, CORE, HISTORY_TAG, HISTORY_RECORD, ASSETS,
                           expected_index, check_core, read_pin, digest)

REGISTRY_SHA = "603c392d35fd9800e4df6d12821cc4bd6f355de31b1cff1280d656fef6b4fbd4"
PINNED = {
    "manifest.json": HISTORY_RECORD["manifest_sha256"],
    "facts.json": "681e2e1702f200517c6d30b13984a8ef1574fa6566ad6dbb4c20166046aba393",
    "facts.csv.gz": "ebcca3e922fa7a62fcb762ccd7327af8f748cca6a562c5609364285264bf57d4",
    "facts.parquet": "82357dce5533d7f7e2c8a8a282893ccd3e9e5b770b59aad735c469fe71025be4",
}


def verify(root=ROOT, bundle=None):
    from nihonmetrics import historical_publication as hp, publication as p
    root = Path(root)
    bundle = Path(bundle) if bundle else root/"releases"/HISTORY_TAG
    if read_pin(root/"core-revision.txt") != CORE:
        raise ValueError("Unapproved core revision")
    if p.canonical((root/"release-index.json").read_bytes()) != expected_index():
        raise ValueError("Changed release index")
    if bundle.resolve()!=bundle.absolute() or not bundle.is_dir() or {x.name for x in bundle.iterdir()}!={"registry.json","release"}:
        raise ValueError("Unexpected or unsafe historical bundle")
    registry=(bundle/"registry.json").read_bytes()
    if digest(registry)!=REGISTRY_SHA or p.canonical(registry)!=HISTORY_RECORD:
        raise ValueError("Changed reviewed historical registry")
    result=hp.validate_local(bundle,HISTORY_RECORD["dataset_id"],HISTORY_RECORD["version"])
    for name in ASSETS:
        if digest((bundle/"release"/name).read_bytes())!=PINNED[name]:
            raise ValueError("Changed exact reviewed artifact: "+name)
    if (not result.publication or len(result.facts)!=25 or len(result.display)!=12
            or {d["language"] for d in result.display}!={"en","ja"}
            or tuple(r["period_id"] for r in result.facts)!=tuple(str(y) for y in range(2000,2025))
            or sum(r["observation_type"]=="census_benchmark" for r in result.facts)!=5
            or len(result.boundaries)!=10 or result.comparison_policy!=hp.POLICY):
        raise ValueError("Unexpected historical admitted scope")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core",type=Path,required=True)
    args=parser.parse_args()
    try:
        check_core(args.core, read_pin(ROOT/"core-revision.txt"))
        sys.path.insert(0,str(args.core.resolve()))
        result=verify()
        print(f"Verified historical {len(result.facts)} admitted observations, manifest {result.manifest_sha256}, "
              f"{len(result.display)} EN/JA reviews, ten boundaries; no upload by verifier.")
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
