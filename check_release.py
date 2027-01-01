"""Verify the exact admitted v1 domain bundle; does not publish or acquire data."""
import argparse
import hashlib
from pathlib import Path
import sys

from check_bootstrap import check_core, read_pin

ROOT = Path(__file__).resolve().parent
TAG = "population-totals-v1"
DATASET = "demographics.estimates.total"
VERSION = "1"
CORE = "0c262ed4e691e095af5a0df839f5cdf8b1d93c92"
BASE = "https://github.com/nihonmetrics/demographics/releases/download/" + TAG + "/"
REGISTRY_SHA = "4c49c8855c4f35fdde122e7fdcc76360a5e5362d9aa47e0ba7a40881dba2ed3f"
MANIFEST_SHA = "89a4ba80bd3db5cbb3780109971a1a16b2de1e7f3fcd5317390d5b62b79646a4"
ASSETS = ("manifest.json", "facts.json", "facts.csv.gz", "facts.parquet")


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def verify(root=ROOT, bundle=None):
    """The shared core validator is the gate, never substitute local shortcuts."""
    from nihonmetrics import publication as p
    root = Path(root)
    bundle = Path(bundle) if bundle else root/"releases"/TAG
    if read_pin(root/"core-revision.txt") != CORE:
        raise ValueError("Unapproved core revision")
    if bundle.resolve() != bundle.absolute() or not bundle.is_dir():
        raise ValueError("Unsafe bundle path")
    if {x.name for x in bundle.iterdir()} != {"registry.json", "release"}:
        raise ValueError("Unexpected private/additional bundle file")
    registry = (bundle/"registry.json").read_bytes()
    if digest(registry) != REGISTRY_SHA:
        raise ValueError("Changed reviewed registry bytes")
    record = p.canonical(registry)
    expected = dict(contract=p.CONTRACT, dataset_id=DATASET, version=VERSION,
                    base_uri=BASE, manifest_sha256=MANIFEST_SHA)
    index = p.canonical((root/"release-index.json").read_bytes())
    if record != expected or index != dict(contract="domain-publication-1.0.0",
                                           domain="demographics",releases=[record]):
        raise ValueError("Changed release index, version or destination")
    validated = p.validate_local(bundle, DATASET, VERSION)
    if (not validated.publication or len(validated.facts) != 4 or len(validated.display) != 12
            or {d["language"] for d in validated.display} != {"en","ja"}):
        raise ValueError("Unexpected admitted scope")
    return validated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    try:
        check_core(args.core, read_pin(ROOT/"core-revision.txt"))
        sys.path.insert(0, str(args.core.resolve()))
        v = verify(ROOT, args.bundle)
        print(f"Verified {len(v.facts)} admitted observations, manifest {v.manifest_sha256}, "
              f"{len(v.display)} EN/JA reviews; no upload by verifier.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
