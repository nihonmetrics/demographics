"""Publish exactly one approved version from protected main after data-checks.

The repository's native release immutability setting MUST be enabled and
verified by the owner before this workflow runs. Never replace assets/tags.
Recover only the exact inspected draft from the original protected-main run;
never create, replace or delete release assets in this recovery.
"""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_release import ROOT, TAG, ASSETS, BASE, CORE, digest, verify, check_core, read_pin

REPO = "nihonmetrics/demographics"
TITLE = "Population totals — 2021–2024 (v1)"
# PR #2 main data-checks passed in run 53064465575. Its publication job
# stopped before publication because draft asset URLs use the untagged id.
# Exact inspected GitHub draft identity, original target and asset ids:
RECOVERY_ID = 505986089
RECOVERY_TARGET = "f36ee77f3bed8fa0ef975d6edcc0096b8be95598"
RECOVERY_SLUG = "untagged-cbe239aaa4077a2c60a6"
RECOVERY_ASSET_IDS = {
    "facts.csv.gz": 981029165, "facts.json": 981029170,
    "facts.parquet": 981029169, "manifest.json": 981029167,
}
RELEASE_WEB = f"https://github.com/{REPO}/releases/"
DRAFT_BASE = RELEASE_WEB + "download/" + RECOVERY_SLUG + "/"
NOTES = (
    "Official Population Estimates: national all-age, both-sex October 1 totals, "
    "2021–2024 selected original annual editions only. Source: Statistics Bureau "
    "of Japan, Population Estimates, Table 1, e-Stat files 000032191042, "
    "000040045487, 000040166025, 000040268910; exact attribution, terms, "
    "edition, retrieval, and source precision are in manifest.json. Processed "
    "by NihonMetrics (selected factual cells; thousand persons ×1000, precision "
    "1000 persons). Independent, not a government service or endorsement. "
    "Original software is Apache-2.0; source facts have separate source rights. "
    "No raw books, interpolation, historical/2025 extension or other series. "
    "Only EN/JA display projections reviewed; ZH/KO remain draft. "
    "Human review: https://github.com/nihonmetrics/nihonmetrics/issues/13#issuecomment-8268956351"
)


def run(*args):
    return subprocess.check_output(args)


def api_list(path):
    pages = json.loads(run("gh","api","--paginate","--slurp",path))
    return [item for page in pages for item in page]


def get_release():
    matches = [x for x in api_list(f"repos/{REPO}/releases?per_page=100") if x["tag_name"] == TAG]
    if len(matches) > 1:
        raise ValueError("Conflicting release records")
    return matches[0] if matches else None


def check_recovery_identity(release):
    """Only the exact inspected unpublished draft may be recovered."""
    if (release.get("id") != RECOVERY_ID
            or release.get("target_commitish") != RECOVERY_TARGET
            or release.get("html_url") != RELEASE_WEB + "tag/" + RECOVERY_SLUG
            or release.get("draft") is not True
            or release.get("immutable") is not False
            or release.get("prerelease") is not False
            or release.get("published_at") is not None
            or release.get("name") != TITLE or release.get("body") != NOTES
            or {a["name"]: a["id"] for a in release["assets"]} != RECOVERY_ASSET_IDS):
        raise ValueError("Unexpected draft identity, target, attribution or assets")


def verify_hosted(release, bundle, *, draft):
    if release["tag_name"] != TAG or release["draft"] != draft:
        raise ValueError("Unexpected release state")
    if draft:
        check_recovery_identity(release)
    if not draft and (release.get("immutable") is not True or release.get("prerelease") is not False):
        raise ValueError("Published release is not immutable or is marked prerelease")
    items = release["assets"]
    if len(items) != len(ASSETS) or {x["name"] for x in items} != set(ASSETS):
        raise ValueError("Unexpected, missing or duplicate release assets")
    with TemporaryDirectory() as tmp:
        downloaded = Path(tmp)
        (downloaded/"registry.json").write_bytes((bundle/"registry.json").read_bytes())
        out = downloaded/"release"
        out.mkdir()
        for asset in items:
            name = asset["name"]
            expected = (bundle/"release"/name).read_bytes()
            if (asset["state"] != "uploaded" or asset["size"] != len(expected)
                    or asset.get("digest") != "sha256:"+digest(expected)
                    or asset["browser_download_url"] != (DRAFT_BASE if draft else BASE)+name
                    or asset.get("url") != f"https://api.github.com/repos/{REPO}/releases/assets/{asset['id']}"):
                raise ValueError("Release asset metadata differs from reviewed bytes")
            if draft:
                content = run("gh","api","-H","Accept: application/octet-stream",
                              f"repos/{REPO}/releases/assets/{asset['id']}")
            else:
                content = run("curl","--fail","--location","--silent","--show-error",
                              "--retry","2","--max-time","60",BASE+name)
            if content != expected:
                raise ValueError("Downloaded asset differs from reviewed bytes: "+name)
            (out/name).write_bytes(content)
            print("draft" if draft else "public", name, digest(content), "verified")
        result = verify(ROOT, downloaded)
        return result


def main():
    if (os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_EVENT_NAME") != "push"
            or os.environ.get("GITHUB_REF") != "refs/heads/main"):
        raise ValueError("Publication limited to protected demographics main push")
    commit = os.environ["GITHUB_SHA"]
    if run("git","rev-parse","HEAD").decode().strip() != commit:
        raise ValueError("Checkout is not the exact checked main SHA")
    core = ROOT/".core"
    check_core(core, read_pin(ROOT/"core-revision.txt"))
    if read_pin(ROOT/"core-revision.txt") != CORE:
        raise ValueError("Unexpected core pin")
    bundle = ROOT/"releases"/TAG
    verify(ROOT, bundle)
    release = get_release()
    if release is None:
        raise ValueError("Inspected draft is missing; never recreate assets")
    if release["draft"]:
        check_recovery_identity(release)
        # Only the immediate successor of the original checked main may
        # perform recovery; unrelated future pushes cannot auto-publish it.
        commit_record = json.loads(run("gh","api",f"repos/{REPO}/git/commits/{commit}"))
        if [p["sha"] for p in commit_record["parents"]] != [RECOVERY_TARGET]:
            raise ValueError("Recovery must immediately follow the original checked main")
        refs = api_list(f"repos/{REPO}/git/matching-refs/tags/{TAG}")
        if any(x["ref"] == "refs/tags/"+TAG for x in refs):
            raise ValueError("Version tag exists before draft publication")
        verify_hosted(release,bundle,draft=True)
        latest = get_release()
        if latest is None:
            raise ValueError("Draft disappeared during verification")
        # No upload/replacement: recheck exact identity, metadata and bytes
        # immediately before publishing by the inspected REST release id.
        verify_hosted(latest,bundle,draft=True)
        run("gh","api","--method","PATCH",f"repos/{REPO}/releases/{RECOVERY_ID}",
            "-F","draft=false","-f","make_latest=false")
        release = get_release()
    if release is None:
        raise ValueError("Published release missing")
    if (release.get("id") != RECOVERY_ID or release.get("target_commitish") != RECOVERY_TARGET
            or release.get("name") != TITLE or release.get("body") != NOTES
            or {a["name"]: a["id"] for a in release["assets"]} != RECOVERY_ASSET_IDS):
        raise ValueError("Published release differs from inspected draft")
    result = verify_hosted(release,bundle,draft=False)
    # A repeat run may verify an already immutable release, but never change it.
    tag_ref = json.loads(run("gh","api",f"repos/{REPO}/git/ref/tags/{TAG}"))
    tag_commit = tag_ref["object"]["sha"]
    if tag_ref["object"]["type"] != "commit":
        raise ValueError("Unexpected tag type")
    if tag_commit != release["target_commitish"]:
        raise ValueError("Tag target differs from release's explicit commit")
    print(f"Immutable release verified: {release['html_url']}; {len(result.facts)} facts; tag commit {tag_commit}")


if __name__ == "__main__":
    main()
