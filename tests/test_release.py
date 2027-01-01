"""Exact admitted bundle and negative gates; never create an actual release in tests."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest
from unittest.mock import patch

from check_release import ROOT, TAG, ASSETS, CORE, MANIFEST_SHA, BASE, digest, verify
import publish_release as publisher


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ("core-revision.txt","release-index.json"):
            shutil.copyfile(ROOT/name,self.root/name)
        self.bundle = self.root/"releases"/TAG
        shutil.copytree(ROOT/"releases"/TAG,self.bundle)

    def test_actual_exact_bundle(self):
        result = verify(self.root)
        self.assertTrue(result.publication)
        self.assertEqual(result.manifest_sha256,MANIFEST_SHA)
        self.assertEqual(len(result.facts),4)
        self.assertEqual(len(result.display),12)

    def test_tampered_asset(self):
        q = self.bundle/"release"/"facts.parquet"
        q.write_bytes(q.read_bytes()+b"X")
        with self.assertRaises(ValueError):
            verify(self.root)

    def test_changed_registry_or_index(self):
        for path in (self.bundle/"registry.json", self.root/"release-index.json"):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(original.replace(b'"version":"1"',b'"version":"2"'))
                with self.assertRaises(ValueError):
                    verify(self.root)
                path.write_bytes(original)

    def test_extra_private_asset(self):
        (self.bundle/"release"/"private.xlsx").write_bytes(b"fictional")
        with self.assertRaisesRegex(ValueError,"Unexpected or missing release asset"):
            verify(self.root)

    def test_extra_bundle_file(self):
        (self.bundle/"source.txt").write_text("test")
        with self.assertRaisesRegex(ValueError,"Unexpected private"):
            verify(self.root)

    def test_pin_mismatch(self):
        (self.root/"core-revision.txt").write_text("0"*40+"\n")
        with self.assertRaisesRegex(ValueError,"Unapproved core revision"):
            verify(self.root)

    def fake_release(self,draft=False):
        files = []
        for i,name in enumerate(ASSETS):
            data = (self.bundle/"release"/name).read_bytes()
            asset_id = publisher.RECOVERY_ASSET_IDS[name]
            files.append(dict(id=asset_id,name=name,state="uploaded",size=len(data),
                              digest="sha256:"+digest(data),
                              url=f"https://api.github.com/repos/{publisher.REPO}/releases/assets/{asset_id}",
                              browser_download_url=(publisher.DRAFT_BASE if draft else BASE)+name))
        return dict(id=publisher.RECOVERY_ID, tag_name=TAG, draft=draft, immutable=not draft,
                    prerelease=False, published_at=None if draft else "2027-01-01T00:00:00Z",
                    name=publisher.TITLE, body=publisher.NOTES,
                    html_url=publisher.RELEASE_WEB+"tag/"+(publisher.RECOVERY_SLUG if draft else TAG),
                    target_commitish=publisher.RECOVERY_TARGET,assets=files)

    def test_hosted_bytes_parity_both_paths(self):
        for draft in (False,True):
            release = self.fake_release(draft)
            binaries = [(self.bundle/"release"/name).read_bytes() for name in ASSETS]
            with patch.object(publisher,"run",side_effect=binaries):
                self.assertEqual(publisher.verify_hosted(release,self.bundle,draft=draft).manifest_sha256,
                                 MANIFEST_SHA)

    def test_mutable_or_tampered_hosted_release_denied(self):
        release = self.fake_release()
        with self.assertRaisesRegex(ValueError,"not immutable"):
            publisher.verify_hosted(release|{"immutable":False},self.bundle,draft=False)
        changed = deepcopy(release)
        changed["assets"][0]["digest"]="sha256:"+"0"*64
        with self.assertRaisesRegex(ValueError,"metadata differs"):
            publisher.verify_hosted(changed,self.bundle,draft=False)
        with patch.object(publisher,"run",return_value=b"changed"):
            with self.assertRaisesRegex(ValueError,"Downloaded asset differs"):
                publisher.verify_hosted(release,self.bundle,draft=False)
        with self.assertRaisesRegex(ValueError,"Unexpected, missing"):
            publisher.verify_hosted(release|{"assets":release["assets"][:-1]},self.bundle,draft=False)

    def test_recovery_rejects_changed_draft_identity_or_url(self):
        draft = self.fake_release(True)
        for field, value in (("id", 123), ("target_commitish", "0"*40),
                             ("html_url", publisher.RELEASE_WEB+"tag/other"),
                             ("body", "different attribution"), ("published_at", "yesterday"),
                             ("immutable", True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                publisher.verify_hosted(draft|{field:value},self.bundle,draft=True)
        for field, value in (("id", 123), ("browser_download_url", BASE+"manifest.json"),
                             ("digest", "sha256:"+"0"*64), ("url", "https://example.invalid/")):
            changed = deepcopy(draft)
            changed["assets"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                publisher.verify_hosted(changed,self.bundle,draft=True)

    def test_published_requires_versioned_not_draft_url(self):
        release = self.fake_release()
        release["assets"][0]["browser_download_url"] = publisher.DRAFT_BASE+"manifest.json"
        with self.assertRaisesRegex(ValueError,"metadata differs"):
            publisher.verify_hosted(release,self.bundle,draft=False)

    def test_exact_recovery_main_only_patches_existing_draft(self):
        draft, published = self.fake_release(True), self.fake_release()
        commit = "1"*40
        calls = []
        env = {"GITHUB_REPOSITORY":publisher.REPO,"GITHUB_EVENT_NAME":"push",
               "GITHUB_REF":"refs/heads/main","GITHUB_SHA":commit}
        def run(*args):
            calls.append(args)
            if args == ("git","rev-parse","HEAD"):
                return commit.encode()
            if args == ("gh","api",f"repos/{publisher.REPO}/git/commits/{commit}"):
                return json.dumps({"parents":[{"sha":publisher.RECOVERY_TARGET}]}).encode()
            if args == ("gh","api",f"repos/{publisher.REPO}/git/ref/tags/{TAG}"):
                return json.dumps({"object":{"sha":publisher.RECOVERY_TARGET,"type":"commit"}}).encode()
            if args[0]=="curl":
                return (self.bundle/"release"/args[-1].rsplit("/",1)[1]).read_bytes()
            if args[:4]==("gh","api","-H","Accept: application/octet-stream"):
                asset_id = int(args[-1].rsplit("/",1)[1])
                name = next(name for name,i in publisher.RECOVERY_ASSET_IDS.items() if i==asset_id)
                return (self.bundle/"release"/name).read_bytes()
            if args == ("gh","api","--method","PATCH",
                       f"repos/{publisher.REPO}/releases/{publisher.RECOVERY_ID}",
                       "-F","draft=false","-f","make_latest=false"):
                return b"{}"
            raise AssertionError(args)
        with patch.dict(publisher.os.environ,env,clear=True), patch.object(publisher,"check_core"), \
                patch.object(publisher,"run",side_effect=run), \
                patch.object(publisher,"get_release",side_effect=[draft,draft,published]), \
                patch.object(publisher,"api_list",return_value=[]):
            publisher.main()
        self.assertEqual(sum(c[:4]==("gh","api","--method","PATCH") for c in calls),1)
        self.assertEqual(sum(c[:4]==("gh","api","-H","Accept: application/octet-stream") for c in calls),8)
        self.assertEqual(sum(c[0]=="curl" for c in calls),4)

    def test_recovery_rejects_unrelated_main(self):
        env = {"GITHUB_REPOSITORY":publisher.REPO,"GITHUB_EVENT_NAME":"push",
               "GITHUB_REF":"refs/heads/main","GITHUB_SHA":"1"*40}
        with patch.dict(publisher.os.environ,env,clear=True), patch.object(publisher,"check_core"), \
                patch.object(publisher,"get_release",return_value=self.fake_release(True)), \
                patch.object(publisher,"run",side_effect=[b"1"*40,b'{"parents":[{"sha":"other"}]}']) as run:
            with self.assertRaisesRegex(ValueError,"immediately follow"):
                publisher.main()
            self.assertEqual(run.call_count,2)

    def test_reject_pr_or_wrong_repository_publication(self):
        with patch.dict("os.environ",{"GITHUB_REPOSITORY":"wrong","GITHUB_EVENT_NAME":"pull_request",
                                     "GITHUB_REF":"refs/pull/2/merge"},clear=True):
            with self.assertRaisesRegex(ValueError,"protected demographics main"):
                publisher.main()
