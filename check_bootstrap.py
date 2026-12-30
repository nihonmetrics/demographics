"""Fail closed on publication or data inventory until the real release contract is approved."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent

def unique(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return value

def check_index(path):
    index = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    expected = {
        "contract": "bootstrap-1.0.0",
        "domain": "demographics",
        "publication_enabled": False,
        "releases": [],
    }
    if type(index) is not dict or index != expected or index["publication_enabled"] is not False:
        raise ValueError("Bootstrap permits no releases or publication")
    return index

def read_pin(path):
    pin = path.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", pin):
        raise ValueError("Expected a full lowercase core commit SHA")
    return pin

def check_core(checkout, pin):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True).strip()
    if git("rev-parse", "HEAD") != pin or git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Core checkout differs from immutable pin or has tracked changes")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, help="Verify an actual Git checkout of the immutable core revision")
    args = parser.parse_args()
    check_index(ROOT / "release-index.json")
    pin = read_pin(ROOT / "core-revision.txt")
    if args.core is not None:
        check_core(args.core, pin)
    print(f"Demographics bootstrap: zero releases; publication disabled; core pin {pin}.")

if __name__ == "__main__":
    main()
