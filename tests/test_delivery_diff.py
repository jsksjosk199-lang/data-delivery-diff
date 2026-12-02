import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills/data-delivery-diff/scripts/data_delivery_diff.py"
sys.path.insert(0, str(SCRIPT.parent))
app = importlib.import_module("data_delivery_diff")


class DeliveryDiffTests(unittest.TestCase):
    def test_demo_distinguishes_scope_and_uses_composite_keys(self):
        run = subprocess.run(
            [sys.executable, str(SCRIPT), "examples/before.csv", "examples/after.csv",
             "--key", "sku", "--key", "market", "--allow-column", "price", "--numeric", "price",
             "--format", "json"],
            cwd=REPO, text=True, capture_output=True, check=False,
        )
        self.assertEqual(run.returncode, 1, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(len(report["changes"]), 3)
        review = [item for item in report["changes"] if not item["allowed"]]
        self.assertEqual(len(review), 1)
        self.assertEqual(review[0]["key"], {"sku": "001", "market": "ca"})
        self.assertEqual(review[0]["column"], "status")

    def test_multiline_records_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            path.write_text('key,label\nA,"line 1\nline 2"\nB,unique\n', encoding="utf-8")
            self.assertEqual(app.load(path, ["key"], set()).rows[("B",)][0], 4)
            path.write_text('key,label\nA,"line 1\nline 2"\nA,duplicate\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r":4: duplicate"):
                app.load(path, ["key"], set())

    def test_schema_and_membership_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            before = Path(directory) / "before.csv"
            after = Path(directory) / "after.csv"
            before.write_text("id,value\n1,a\n", encoding="utf-8")
            after.write_text("id,amount\n2,b\n", encoding="utf-8")
            report = app.compare(before, after, ["id"], set(), set(), True, True)
            self.assertEqual(report["outside_scope"], 2)
            self.assertEqual([item["kind"] for item in report["changes"]],
                             ["column_removed", "column_added", "row_removed", "row_added"])
