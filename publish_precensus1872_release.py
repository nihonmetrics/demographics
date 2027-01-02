"""Create only the exact 1872–1919 pre-census version, draft verify, publish and read back.

Native release immutability must already be enabled and checked. No existing
draft auto-recovery, no replacement or deletion, no tag/branch mutation.
"""
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from check_release import ROOT, CORE, ASSETS, PRECENSUS_TAG as TAG, PRECENSUS_RECORD, check_core, read_pin, digest
from check_precensus1872_release import verify
from publish_release import REPO, run, api_list

BASE=PRECENSUS_RECORD["base_uri"]
RELEASE_WEB=f"https://github.com/{REPO}/releases/"
PREVIOUS_MAIN="c5b6249ff8720c34f0adf649a604080b521f7cc6"
TITLE="1872–1919 pre-census Japanese population in historical Japan proper (v1)"
NOTES=(
    "Statistics Bureau of Japan, Japan Statistical Yearbook 2027 (76th), Table 2-1A, "
    "November 20, 2026 edition: "
    "https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx. "
    "Source reuse policy: https://www.stat.go.jp/info/riyou.html. "
    "Processed by NihonMetrics: 48 selected factual total cells C13:C37 and C54:C76, "
    "scaled from thousand persons to persons with original 1,000-person precision retained. "
    "Japanese nationals in historical Japan proper (territorial equivalence not established); "
    "1872 lunar January-end converted to March 8; solar January 1 from 1873; "
    "agency linked estimates have a 1899 methodology boundary. 1920 January 1 and sex cells "
    "were diagnostic only and are excluded. No automatic comparisons, joins, interpolation, "
    "cross-edition comparison or modern all-person equivalence. "
    "Exact source attribution, provenance, transformations and checksums in manifest.json. "
    "No raw workbook or private review files. Original software Apache-2.0 only; "
    "separate source-specific data rights. Independent, not a government service or endorsement. "
    "EN/JA review targets approved; ZH/KO remain unreviewed. Owner attestation: "
    "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8301418903"
)


def get_release():
    matches=[x for x in api_list(f"repos/{REPO}/releases?per_page=100") if x["tag_name"]==TAG]
    if len(matches)>1:
        raise ValueError("Conflicting 1872–1919 pre-census releases")
    return matches[0] if matches else None


def tag_absent():
    refs=api_list(f"repos/{REPO}/git/matching-refs/tags/{TAG}")
    if any(x["ref"]=="refs/tags/"+TAG for x in refs):
        raise ValueError("1872–1919 pre-census tag already exists before publication")


def draft_identity(release):
    # GitHub draft asset URLs use a temporary untagged slug, not the final tag.
    prefix=RELEASE_WEB+"tag/"
    url=release.get("html_url","")
    if not url.startswith(prefix) or not re.fullmatch(r"untagged-[0-9a-f]+",url[len(prefix):]):
        raise ValueError("Unexpected draft URL")
    slug=url[len(prefix):]
    return (release["id"],release["target_commitish"],slug,
            tuple(sorted((a["name"],a["id"]) for a in release["assets"])))


def verify_hosted(release,bundle,*,draft,target):
    if (release.get("tag_name")!=TAG or release.get("draft") is not draft
            or release.get("prerelease") is not False or release.get("target_commitish")!=target
            or release.get("name")!=TITLE or release.get("body")!=NOTES
            or release.get("immutable") is not (not draft)
            or (release.get("published_at") is None)!=draft):
        raise ValueError("Unexpected 1872–1919 pre-census release identity, attribution or immutability")
    if draft:
        _,_,slug,_=draft_identity(release)
        base=RELEASE_WEB+"download/"+slug+"/"
    else:
        if release.get("html_url")!=RELEASE_WEB+"tag/"+TAG:
            raise ValueError("Unexpected published URL")
        base=BASE
    items=release["assets"]
    if len(items)!=len(ASSETS) or {a["name"] for a in items}!=set(ASSETS):
        raise ValueError("Unexpected, missing or duplicate 1872–1919 pre-census artifacts")
    with TemporaryDirectory() as tmp:
        downloaded=Path(tmp)
        (downloaded/"registry.json").write_bytes((bundle/"registry.json").read_bytes())
        out=downloaded/"release"
        out.mkdir()
        for asset in items:
            name=asset["name"]
            expected=(bundle/"release"/name).read_bytes()
            if (asset["state"]!="uploaded" or asset["size"]!=len(expected)
                    or asset.get("digest")!="sha256:"+digest(expected)
                    or asset["browser_download_url"]!=base+name
                    or asset.get("url")!=f"https://api.github.com/repos/{REPO}/releases/assets/{asset['id']}"):
                raise ValueError("1872–1919 pre-census release asset metadata differs from reviewed bytes")
            if draft:
                content=run("gh","api","-H","Accept: application/octet-stream",
                            f"repos/{REPO}/releases/assets/{asset['id']}")
            else:
                content=run("curl","--fail","--location","--silent","--show-error",
                            "--retry","2","--max-time","60",BASE+name)
            if content!=expected:
                raise ValueError("Downloaded 1872–1919 pre-census bytes differ: "+name)
            (out/name).write_bytes(content)
            print("draft" if draft else "public",name,digest(content),"verified")
        return verify(ROOT,downloaded)


def main():
    if (os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_EVENT_NAME")!="push"
            or os.environ.get("GITHUB_REF")!="refs/heads/main"):
        raise ValueError("Publication limited to protected demographics main push")
    commit=os.environ["GITHUB_SHA"]
    if run("git","rev-parse","HEAD").decode().strip()!=commit:
        raise ValueError("Checkout is not the exact checked main SHA")
    check_core(ROOT/".core",read_pin(ROOT/"core-revision.txt"))
    if read_pin(ROOT/"core-revision.txt")!=CORE:
        raise ValueError("Unexpected core pin")
    bundle=ROOT/"releases"/TAG
    verify(ROOT,bundle)
    release=get_release()
    if release is None:
        record=json.loads(run("gh","api",f"repos/{REPO}/git/commits/{commit}"))
        if [p["sha"] for p in record["parents"]]!=[PREVIOUS_MAIN]:
            raise ValueError("New 1872–1919 pre-census release must follow the prior checked main")
        tag_absent()
        # Only this exact protected main checkout can originate a new draft.
        run("gh","release","create",TAG,*(str(bundle/"release"/name) for name in ASSETS),
            "--repo",REPO,"--target",commit,"--draft","--latest=false","--title",TITLE,"--notes",NOTES)
        release=get_release()
        if release is None:
            raise ValueError("New draft missing")
        verify_hosted(release,bundle,draft=True,target=commit)
        identity=draft_identity(release)
        latest=get_release()
        if latest is None or draft_identity(latest)!=identity:
            raise ValueError("Draft identity changed; stop")
        verify_hosted(latest,bundle,draft=True,target=commit)
        tag_absent()
        run("gh","api","--method","PATCH",f"repos/{REPO}/releases/{release['id']}",
            "-F","draft=false","-f","make_latest=false")
        release=get_release()
        if (release is None or release.get("id")!=identity[0]
                or tuple(sorted((a["name"],a["id"]) for a in release["assets"]))!=identity[3]
                or release.get("target_commitish")!=commit):
            raise ValueError("Published 1872–1919 pre-census identity differs from verified draft")
    elif release["draft"]:
        raise ValueError("Existing draft: stop for inspection, never overwrite or automatically publish")
    target=release["target_commitish"]
    if not re.fullmatch(r"[0-9a-f]{40}",target):
        raise ValueError("Expected explicit commit target")
    result=verify_hosted(release,bundle,draft=False,target=target)
    tag=json.loads(run("gh","api",f"repos/{REPO}/git/ref/tags/{TAG}"))["object"]
    if tag.get("type")!="commit" or tag.get("sha")!=target:
        raise ValueError("1872–1919 pre-census tag target differs from explicit release commit")
    print(f"Immutable 1872–1919 pre-census release verified: {release['html_url']}; {len(result.facts)} facts; tag commit {target}")


if __name__=="__main__":
    main()
