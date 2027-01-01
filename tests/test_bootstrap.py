import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from check_bootstrap import ROOT, check_core, check_index, read_pin

class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "index.json"
        self.write({"contract": "bootstrap-1.0.0", "domain": "demographics",
                    "publication_enabled": False, "releases": []})
        self.index = check_index(self.path)

    def write(self, obj):
        self.path.write_text(json.dumps(obj), encoding="utf-8")

    def test_legacy_bootstrap_index_is_empty_and_disabled(self):
        self.assertIs(self.index["publication_enabled"], False)
        self.assertEqual(self.index["releases"], [])

    def test_attempted_release_rejected(self):
        self.write(self.index | {"releases": [{"dataset_id": "demographics.population"}]})
        with self.assertRaisesRegex(ValueError, "no releases"):
            check_index(self.path)

    def test_publication_flag_rejected(self):
        for value in (True, 0, "false", None):
            self.write(self.index | {"publication_enabled": value})
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_index(self.path)

    def test_unknown_contract_or_fields_rejected(self):
        for obj in (self.index | {"contract": "v2"}, self.index | {"approval": True}, {}):
            self.write(obj)
            with self.assertRaises(ValueError):
                check_index(self.path)

    def test_duplicate_json_key_rejected(self):
        self.path.write_text('{"publication_enabled":true,"publication_enabled":false}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check_index(self.path)

    def test_full_core_pin_required(self):
        self.assertEqual(len(read_pin(ROOT / "core-revision.txt")), 40)
        for val in ("main", "dbe7bef", "X"*40, ""):
            self.path.write_text(val, encoding="ascii")
            with self.assertRaises(ValueError):
                read_pin(self.path)

    def test_core_checkout_requires_exact_clean_commit(self):
        pin = read_pin(ROOT / "core-revision.txt")
        with patch("check_bootstrap.subprocess.check_output", side_effect=[pin+"\n", ""]):
            check_core(Path(self.temp.name), pin)
        for responses in (["0"*40+"\n"], [pin+"\n", " M nihonmetrics/rights.py\n"]):
            with patch("check_bootstrap.subprocess.check_output", side_effect=responses):
                with self.assertRaisesRegex(ValueError, "differs"):
                    check_core(Path(self.temp.name), pin)
