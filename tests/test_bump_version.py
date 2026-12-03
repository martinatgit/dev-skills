"""scripts/bump-version.py: one number, one commit, one tag."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "bump-version.py"
MANIFEST_TEXT = '{\n  "name": "demo",\n  "metadata": {\n    "description": "d",\n    "version": "0.1.1"\n  }\n}\n'


class BumpVersionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / ".claude-plugin" / "marketplace.json"
        self.manifest.parent.mkdir()
        self.manifest.write_bytes(MANIFEST_TEXT.encode("utf-8"))
        (self.root / "notes.txt").write_text("one\n", encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "tag.gpgsign", "false")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")

    def git(self, *args):
        out = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=False)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.strip()

    def bump(self, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--repo-root", str(self.root), *args],
                              capture_output=True, text=True, check=False)

    def version(self):
        return json.loads(self.manifest.read_text(encoding="utf-8"))["metadata"]["version"]

    def test_shows_the_current_version(self):
        out = self.bump()
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "0.1.1"))

    def test_patch_minor_major_and_explicit(self):
        for target, expected in (("patch", "0.1.2"), ("minor", "0.2.0"), ("major", "1.0.0"), ("1.4.2", "1.4.2")):
            out = self.bump(target)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(self.version(), expected)
            self.assertEqual(self.git("log", "-1", "--format=%s"), "chore: bump version to " + expected)
            self.assertEqual(self.git("describe", "--tags", "--exact-match"), "v" + expected)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_only_the_number_changes_and_other_work_is_left_alone(self):
        (self.root / "notes.txt").write_text("two\n", encoding="utf-8")
        self.assertEqual(self.bump("patch").returncode, 0)
        self.assertEqual(self.manifest.read_bytes().decode("utf-8"), MANIFEST_TEXT.replace("0.1.1", "0.1.2"))
        self.assertEqual(self.git("show", "--stat", "--format=", "HEAD").split("|")[0].strip(),
                         ".claude-plugin/marketplace.json")
        self.assertIn("notes.txt", self.git("status", "--porcelain"))

    def test_dry_run_and_no_tag(self):
        out = self.bump("minor", "--dry-run")
        self.assertEqual(out.returncode, 0)
        self.assertIn("0.1.1 -> 0.2.0", out.stdout)
        self.assertEqual(self.version(), "0.1.1")
        self.assertEqual(self.git("tag"), "")
        self.assertEqual(self.bump("minor", "--no-tag").returncode, 0)
        self.assertEqual(self.version(), "0.2.0")
        self.assertEqual(self.git("tag"), "")

    def test_refusals_change_nothing(self):
        head = self.git("rev-parse", "HEAD")
        for target, message in (("0.1.1", "not higher"), ("0.0.9", "not higher"), ("banana", "not major"),
                                ("1.2", "not major")):
            out = self.bump(target)
            self.assertEqual(out.returncode, 2, target)
            self.assertIn(message, out.stderr)
        self.git("tag", "v0.1.2")
        out = self.bump("patch")
        self.assertEqual(out.returncode, 2)
        self.assertIn("already exists", out.stderr)
        self.manifest.write_bytes(MANIFEST_TEXT.replace('"d"', '"changed"').encode("utf-8"))
        out = self.bump("minor")
        self.assertEqual(out.returncode, 2)
        self.assertIn("uncommitted changes", out.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.assertEqual(self.version(), "0.1.1")

    def add_plugin_manifest(self, version):
        plugin = self.manifest.with_name("plugin.json")
        plugin.write_bytes(json.dumps({"name": "demo", "version": version}, indent=2).encode("utf-8"))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "add plugin manifest")
        return plugin

    def test_plugin_manifest_is_bumped_in_the_same_commit(self):
        plugin = self.add_plugin_manifest("0.1.1")
        out = self.bump("minor")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(plugin.read_text(encoding="utf-8"))["version"], "0.2.0")
        self.assertEqual(self.version(), "0.2.0")
        changed = self.git("show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(sorted(changed), [".claude-plugin/marketplace.json", ".claude-plugin/plugin.json"])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_disagreeing_manifests_are_refused(self):
        self.add_plugin_manifest("0.1.0")
        out = self.bump("patch")
        self.assertEqual(out.returncode, 2)
        self.assertIn("manifests disagree", out.stderr)
        self.assertEqual(self.version(), "0.1.1")

    def test_check_reports_whether_the_version_is_tagged(self):
        self.assertEqual(self.bump("--check").returncode, 1)
        self.git("tag", "v0.1.1")
        self.assertEqual(self.bump("--check").returncode, 0)

    def test_push_sends_branch_and_tag(self):
        remote = self.root.parent / (self.root.name + "-remote.git")
        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        self.addCleanup(lambda: __import__("shutil").rmtree(remote, ignore_errors=True))
        self.git("remote", "add", "origin", str(remote))
        out = self.bump("patch", "--push")
        self.assertEqual(out.returncode, 0, out.stderr)
        refs = subprocess.run(["git", "--git-dir", str(remote), "show-ref"],
                              capture_output=True, text=True, check=True).stdout
        self.assertIn("refs/heads/main", refs)
        self.assertIn("refs/tags/v0.1.2", refs)


if __name__ == "__main__":
    unittest.main()
