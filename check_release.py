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
CORE = "ab121ed5e2091a161db08b7ae4bb5866fe1c378f"
BASE = "https://github.com/nihonmetrics/demographics/releases/download/" + TAG + "/"
REGISTRY_SHA = "4c49c8855c4f35fdde122e7fdcc76360a5e5362d9aa47e0ba7a40881dba2ed3f"
MANIFEST_SHA = "89a4ba80bd3db5cbb3780109971a1a16b2de1e7f3fcd5317390d5b62b79646a4"
ASSETS = ("manifest.json", "facts.json", "facts.csv.gz", "facts.parquet")
HISTORY_TAG = "population-history-ja-corrected-v1"
HISTORY_RECORD = dict(
    contract="public-historical-aggregate-1.0.0",
    dataset_id="demographics.estimates.historical.jacorrected", version="1",
    base_uri="https://github.com/nihonmetrics/demographics/releases/download/"+HISTORY_TAG+"/",
    manifest_sha256="e4574a805903e5a25989a135787528cf68d3a0c5abd1b3ff7cf246cd02d888fc",
)


CENSUSBASE_TAG = "population-censusbase-2025-v1"
CENSUSBASE_RECORD = dict(
    contract="public-censusbase2025-aggregate-1.0.0",
    dataset_id="demographics.estimates.censusbase2025", version="1",
    base_uri="https://github.com/nihonmetrics/demographics/releases/download/"+CENSUSBASE_TAG+"/",
    manifest_sha256="09fbcc2b910d956f4b6a86561017453dbdb510aad2ab9f401a8308181e1ac055",
)


PRECENSUS_TAG = "population-precensus-1872-v1"
PRECENSUS_RECORD = dict(
    contract="public-precensus1872-aggregate-1.0.0",
    dataset_id="demographics.estimates.precensus1872", version="1",
    base_uri="https://github.com/nihonmetrics/demographics/releases/download/"+PRECENSUS_TAG+"/",
    manifest_sha256="4e3eedbe572e79a36562380f56df69922ef11034a5e09a2a2f75fe0ae5fe6d30",
)


def expected_index():
    return dict(contract="domain-publication-1.0.0", domain="demographics", releases=[
        dict(contract="public-aggregate-1.0.0",dataset_id=DATASET,version=VERSION,
             base_uri=BASE,manifest_sha256=MANIFEST_SHA), HISTORY_RECORD, CENSUSBASE_RECORD, PRECENSUS_RECORD])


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
    if record != expected or index != expected_index():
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
