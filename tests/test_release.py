"""Exact admitted bundle and negative gates; never create an actual release in tests."""
from copy import deepcopy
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
            files.append(dict(id=i+1,name=name,state="uploaded",size=len(data),
                              digest="sha256:"+digest(data),browser_download_url=BASE+name))
        return dict(tag_name=TAG,draft=draft,immutable=not draft,prerelease=False,assets=files)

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

    def test_reject_pr_or_wrong_repository_publication(self):
        with patch.dict("os.environ",{"GITHUB_REPOSITORY":"wrong","GITHUB_EVENT_NAME":"pull_request",
                                     "GITHUB_REF":"refs/pull/2/merge"},clear=True):
            with self.assertRaisesRegex(ValueError,"protected demographics main"):
                publisher.main()
