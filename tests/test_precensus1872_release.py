"""Test exact candidate admission and simulated publication, never actual upload."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from check_release import ROOT, ASSETS, PRECENSUS_TAG, PRECENSUS_RECORD, digest
from check_precensus1872_release import verify
import publish_precensus1872_release as pub


class PrecensusReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for name in ("core-revision.txt","release-index.json"):
            shutil.copyfile(ROOT/name,self.root/name)
        self.bundle=self.root/"releases"/PRECENSUS_TAG
        shutil.copytree(ROOT/"releases"/PRECENSUS_TAG,self.bundle)
        self.commit="1"*40

    def test_exact_cohort_and_stable_policy(self):
        result=verify(self.root)
        self.assertTrue(result.publication)
        self.assertEqual(result.manifest_sha256,PRECENSUS_RECORD["manifest_sha256"])
        self.assertEqual(len(result.facts),48)
        self.assertEqual(len(result.boundaries),3)
        self.assertEqual(len(result.display),12)
        self.assertFalse(result.comparison_policy["automatic_comparisons"])
        self.assertEqual(result.comparison_policy["joins"],[])
        self.assertTrue(result.comparison_policy["display_points_only"])
        self.assertFalse(result.comparison_policy["cross_edition_comparisons"])
        self.assertEqual([b["period_id"] for b in result.boundaries],["1872","1873","1899"])
        self.assertEqual([r["reference_date"] for r in result.facts[:2]],["1872-03-08","1873-01-01"])
        self.assertEqual(result.facts[-1]["reference_date"],"1919-01-01")
        self.assertNotIn("1920",{r["period_id"] for r in result.facts})

    def test_tampered_assets_registry_or_index(self):
        for path in (self.bundle/"registry.json", self.root/"release-index.json",
                     *(self.bundle/"release"/name for name in ASSETS)):
            data=path.read_bytes()
            path.write_bytes(data+b"X")
            with self.subTest(path=path),self.assertRaises(ValueError):
                verify(self.root)
            path.write_bytes(data)

    def test_private_asset_or_pin_denied(self):
        extra=self.bundle/"release"/"source.pdf"
        extra.write_bytes(b"test only")
        with self.assertRaises(ValueError):
            verify(self.root)
        extra.unlink()
        (self.root/"core-revision.txt").write_text("0"*40+"\n")
        with self.assertRaisesRegex(ValueError,"Unapproved core"):
            verify(self.root)

    def fake_release(self,draft):
        slug="untagged-abc123" if draft else PRECENSUS_TAG
        base=pub.RELEASE_WEB+"download/"+slug+"/"
        return dict(id=123,tag_name=PRECENSUS_TAG, draft=draft, immutable=not draft,
                    prerelease=False, published_at=None if draft else "2027-01-01T00:00:00Z",
                    name=pub.TITLE,body=pub.NOTES,html_url=pub.RELEASE_WEB+"tag/"+slug,
                    target_commitish=self.commit,assets=[
                        dict(id=i,name=name,state="uploaded",size=len(data),digest="sha256:"+digest(data),
                             url=f"https://api.github.com/repos/{pub.REPO}/releases/assets/{i}",
                             browser_download_url=base+name)
                        for i,name in enumerate(ASSETS,1)
                        for data in [(self.bundle/"release"/name).read_bytes()]])

    def test_draft_and_public_download_revalidated(self):
        for draft in (True,False):
            with patch.object(pub,"run",side_effect=[(self.bundle/"release"/name).read_bytes() for name in ASSETS]):
                result=pub.verify_hosted(self.fake_release(draft),self.bundle,draft=draft,target=self.commit)
                self.assertEqual(result.manifest_sha256,PRECENSUS_RECORD["manifest_sha256"])

    def test_changed_identity_mutable_or_mismatched_assets_denied(self):
        pub_release=self.fake_release(False)
        for change in (dict(immutable=False),dict(body="wrong source"),dict(target_commitish="0"*40),
                       dict(html_url="https://example.invalid"),dict(prerelease=True),
                       dict(assets=pub_release["assets"][:-1])):
            with self.subTest(change=change),self.assertRaises(ValueError):
                pub.verify_hosted(pub_release|change,self.bundle,draft=False,target=self.commit)
        for k,v in (("digest","sha256:"+"0"*64),("browser_download_url",pub.BASE+"wrong"),
                    ("url","https://example.invalid")):
            draft=self.fake_release(True)
            draft["assets"][0][k]=v
            with self.assertRaises(ValueError):
                pub.verify_hosted(draft,self.bundle,draft=True,target=self.commit)
        with patch.object(pub,"run",return_value=b"wrong"),self.assertRaisesRegex(ValueError,"bytes differ"):
            pub.verify_hosted(pub_release,self.bundle,draft=False,target=self.commit)

    def test_existing_draft_denied_no_mutation(self):
        env={"GITHUB_REPOSITORY":pub.REPO,"GITHUB_EVENT_NAME":"push","GITHUB_REF":"refs/heads/main",
             "GITHUB_SHA":self.commit}
        with patch.dict(pub.os.environ,env,clear=True),patch.object(pub,"check_core"),              patch.object(pub,"get_release",return_value=self.fake_release(True)),              patch.object(pub,"run",return_value=self.commit.encode()) as run:
            with self.assertRaisesRegex(ValueError,"Existing draft"):
                pub.main()
            self.assertEqual(run.call_count,1)

    def test_new_draft_two_verified_reads_then_publish_and_readback(self):
        env={"GITHUB_REPOSITORY":pub.REPO,"GITHUB_EVENT_NAME":"push","GITHUB_REF":"refs/heads/main",
             "GITHUB_SHA":self.commit}
        draft=self.fake_release(True)
        published=self.fake_release(False)
        calls=[]
        def run(*args):
            calls.append(args)
            if args==("git","rev-parse","HEAD"):
                return self.commit.encode()
            if args==("gh","api",f"repos/{pub.REPO}/git/commits/{self.commit}"):
                return json.dumps({"parents":[{"sha":pub.PREVIOUS_MAIN}]}).encode()
            if args[:3]==("gh","release","create") or args[:4]==("gh","api","--method","PATCH"):
                return b"{}"
            if args[:4]==("gh","api","-H","Accept: application/octet-stream"):
                name=ASSETS[int(args[-1].rsplit("/",1)[1])-1]
                return (self.bundle/"release"/name).read_bytes()
            if args[0]=="curl":
                return (self.bundle/"release"/args[-1].rsplit("/",1)[1]).read_bytes()
            if args==("gh","api",f"repos/{pub.REPO}/git/ref/tags/{PRECENSUS_TAG}"):
                return json.dumps({"object":{"type":"commit","sha":self.commit}}).encode()
            raise AssertionError(args)
        with patch.dict(pub.os.environ,env,clear=True),patch.object(pub,"check_core"),              patch.object(pub,"get_release",side_effect=[None,draft,draft,published]),              patch.object(pub,"api_list",return_value=[]),patch.object(pub,"run",side_effect=run):
            pub.main()
        self.assertEqual(sum(c[:3]==("gh","release","create") for c in calls),1)
        self.assertEqual(sum(c[:4]==("gh","api","--method","PATCH") for c in calls),1)
        self.assertEqual(sum(c[:4]==("gh","api","-H","Accept: application/octet-stream") for c in calls),8)
        self.assertEqual(sum(c[0]=="curl" for c in calls),4)

    def test_wrong_entry_point_or_preexisting_tag_denied(self):
        with patch.dict(pub.os.environ,{"GITHUB_REPOSITORY":pub.REPO,"GITHUB_EVENT_NAME":"pull_request",
                                        "GITHUB_REF":"refs/pull/4/merge"},clear=True):
            with self.assertRaisesRegex(ValueError,"protected demographics main"):
                pub.main()
        with patch.object(pub,"api_list",return_value=[{"ref":"refs/tags/"+PRECENSUS_TAG}]):
            with self.assertRaisesRegex(ValueError,"tag already exists"):
                pub.tag_absent()
