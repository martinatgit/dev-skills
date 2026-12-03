"""The coordinator's id check: mission bookkeeping must not reach project artifacts."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "skills" / "coordinator" / "scripts" / "check_ids.py"


class CheckIdsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.workspace = self.root / "tmp" / "coordinator" / "handbook-refresh"
        (self.workspace / "briefs").mkdir(parents=True)
        (self.workspace / "reports").mkdir()
        self.write(self.workspace / "20-tasks.json", json.dumps([
            {"id": 1, "task": "T1", "parent": "", "title": "Write chapters", "status": "running"},
            {"id": 2, "task": "T1.2", "parent": "T1", "title": "Billing chapter", "status": "done"},
        ]))
        self.write(self.workspace / "30-decisions.md", "## R-04 Use finance as approver\n")
        self.write(self.workspace / "40-findings.json", json.dumps([
            {"id": 7, "title": "Glossary gap", "severity": "cosmetic"},
        ]))
        self.write(self.workspace / "briefs" / "T1.2-author.md", "# Brief T1.2\n")

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_check(self, *files, extra=()):
        args = [sys.executable, "-B", str(SCRIPT), "--workspace", str(self.workspace)]
        for value in extra:
            args += ["--extra", value]
        return subprocess.run(args + [str(f) for f in files],
                              capture_output=True, text=True, check=False)

    def test_clean_file_passes(self):
        doc = self.write(self.root / "docs" / "billing.md",
                         "Refunds are approved by finance.\n")
        out = self.run_check(doc)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(out.stdout, "")

    def test_reports_each_mission_id_with_its_line(self):
        doc = self.write(self.root / "docs" / "billing.md",
                         "Intro.\nAs decided in R-04 (task T1.2), see F-07.\n")
        out = self.run_check(doc)
        self.assertEqual(out.returncode, 1)
        lines = out.stdout.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(":2: mission id" in line for line in lines))
        for expected in ("'R-04'", "'T1.2'", "'F-07'"):
            self.assertIn(expected, out.stdout)

    def test_ids_the_mission_never_used_are_not_reported(self):
        doc = self.write(self.root / "docs" / "spec.md",
                         "Requirement R-A9 holds. See R-05 and T12 and T1.2.3.\n")
        out = self.run_check(doc)
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_slug_brief_name_and_extra_are_found(self):
        doc = self.write(self.root / "docs" / "notes.md",
                         "From handbook-refresh, brief T1.2-author, agent a81f.\n")
        out = self.run_check(doc, extra=["a81f"])
        self.assertEqual(out.returncode, 1)
        for expected in ("'handbook-refresh'", "'T1.2-author'", "'a81f'"):
            self.assertIn(expected, out.stdout)

    def test_list_items_are_found_by_prefix_and_register_id(self):
        doc = self.write(self.root / "docs" / "notes.md", "See F-7 and I-7.\n")
        out = self.run_check(doc)
        self.assertEqual(out.returncode, 1)
        self.assertIn("'F-7'", out.stdout)
        self.assertNotIn("I-7", out.stdout)

    def test_id_in_file_name_is_found(self):
        doc = self.write(self.root / "docs" / "billing-T1.2.md", "Clean text.\n")
        out = self.run_check(doc)
        self.assertEqual(out.returncode, 1)
        self.assertIn("in the file name", out.stdout)

    def test_workspace_files_are_skipped(self):
        out = self.run_check(self.workspace / "20-tasks.json")
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_binary_file_is_named_and_does_not_fail(self):
        binary = self.root / "docs" / "deck.pptx"
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_bytes(b"PK\x03\x04\x00\x00T1.2")
        out = self.run_check(binary)
        self.assertEqual(out.returncode, 0)
        self.assertIn("not scanned", out.stderr)

    def test_missing_workspace_is_a_usage_error(self):
        out = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--workspace", str(self.root / "nope"), "x.md"],
            capture_output=True, text=True, check=False)
        self.assertEqual(out.returncode, 2)


if __name__ == "__main__":
    unittest.main()
