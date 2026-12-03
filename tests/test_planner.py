import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pqc_planner.cli import assess, read_rows, reports, save_snapshot, INVENTORY

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
INV = EXAMPLES / "standalone-inventory.csv"
CONTEXT = EXAMPLES / "context.csv"


class PlannerTests(unittest.TestCase):
    def test_golden_reports_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan"
            args = [sys.executable, "-m", "pqc_planner.cli", "--inventory", str(INV),
                    "--context", str(CONTEXT), "--out-dir", str(out)]
            for _ in range(2):
                subprocess.run(args, check=True, capture_output=True)
            for name in ("backlog.csv", "briefing.md"):
                self.assertEqual((out / name).read_bytes(), (EXAMPLES / "plan" / name).read_bytes())
            with self.assertRaises(ValueError):
                save_snapshot(out, {"backlog.csv": "changed", "briefing.md": "changed"})

    def test_missing_inputs_and_unresponsive_vendor(self):
        data = reports(INV, CONTEXT, 10)
        rows = list(csv.DictReader(io.StringIO(data["backlog.csv"])))
        self.assertEqual([r["priority"] for r in rows], ["P1", "P2", "P3"])
        self.assertIn("key exchange", rows[0]["next_action"])
        self.assertIn("procurement", rows[0]["follow_up"])
        self.assertIn("Assign", rows[1]["next_action"])
        self.assertIn("bounded pilot", rows[2]["next_action"])

    def test_threshold_and_invalid_evidence(self):
        asset = read_rows(INV, INVENTORY)["staff-access"]
        context = dict(criticality="low", confidentiality_years="10", vendor_status="ready",
                       change_window="2027-01-25")
        self.assertEqual(assess(asset, context, 10)["priority"], "P1")
        self.assertEqual(assess(asset, context, 11)["priority"], "P3")
        for changed in [{"key_exchange_evidence": "unknown"}, {"observed_on": "2026-02-31"},
                        {"schema_version": "2"}]:
            with self.assertRaises(ValueError):
                assess({**asset, **changed}, context, 10)

    def test_unknown_context_id_and_duplicate_asset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.csv"
            path.write_text(CONTEXT.read_text().replace("staff-access", "typo"))
            with self.assertRaisesRegex(ValueError, "unknown asset IDs"):
                reports(INV, path, 10)
            path.write_text(INV.read_text() + INV.read_text().splitlines()[1] + "\n")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                reports(path, CONTEXT, 10)
