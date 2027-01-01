"""Publish exactly one approved version from protected main after data-checks.

The repository's native release immutability setting MUST be enabled and
verified by the owner before this workflow runs. Never replace assets/tags.
A failed draft remains unpublished for investigation; never delete/retry it.
"""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_release import ROOT, TAG, ASSETS, BASE, CORE, digest, verify, check_core, read_pin

REPO = "nihonmetrics/demographics"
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


def verify_hosted(release, bundle, *, draft):
    if release["tag_name"] != TAG or release["draft"] != draft:
        raise ValueError("Unexpected release state")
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
                    or asset["browser_download_url"] != BASE+name):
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
            print(name, digest(content), "verified")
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
        refs = api_list(f"repos/{REPO}/git/matching-refs/tags/{TAG}")
        if any(x["ref"] == "refs/tags/"+TAG for x in refs):
            raise ValueError("Version tag already exists without matching release")
        # Explicit target from successful exact protected-main checks; draft first.
        run("gh","release","create",TAG,*(str(bundle/"release"/name) for name in ASSETS),
            "--repo",REPO,"--target",commit,"--draft","--latest=false",
            "--title","Population totals — 2021–2024 (v1)","--notes",NOTES)
        release = get_release()
        if release is None or release["target_commitish"] != commit:
            raise ValueError("Draft missing or target commit mismatch")
        verify_hosted(release,bundle,draft=True)
        run("gh","release","edit",TAG,"--repo",REPO,"--draft=false","--latest=false")
        release = get_release()
    elif release["draft"]:
        raise ValueError("Existing draft: inspect; never overwrite or automatically publish")
    if release is None:
        raise ValueError("Published release missing")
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
