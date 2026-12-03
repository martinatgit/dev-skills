"""Configuration resolution for the coordinator skill, run from a consuming project."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "skills" / "coordinator" / "scripts"


class CoordinatorConfigTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / ".git").mkdir()
        self.cwd = self.root / "sub"
        self.cwd.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("COORDINATOR_")}
        self.env["XDG_CONFIG_HOME"] = str(self.root / "user-config")
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"

    def run_script(self, name, *args, env=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / name), *args],
            cwd=self.cwd, env={**self.env, **(env or {})},
            capture_output=True, text=True, check=False,
        )

    def resolved(self, env=None):
        out = self.run_script("resolve_config.py", "--all", env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        return dict(line.split("=", 1) for line in out.stdout.splitlines())

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_defaults_and_check_requires_workspace(self):
        values = self.resolved()
        self.assertEqual(values["workspace_dir"], "")
        self.assertEqual(values["analysis_skill"], "reason-through")
        check = self.run_script("resolve_config.py", "--check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("workspace_dir is not set", check.stderr)

    def test_first_use_write_then_check_passes(self):
        out = self.run_script("configure.py", "--scope", "project", "--non-interactive",
                              "--workspace-dir", "tmp/coordinator")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue((self.root / ".coordinator" / "config.yaml").is_file())
        self.assertEqual(self.resolved()["workspace_dir"], "tmp/coordinator")
        self.assertEqual(self.run_script("resolve_config.py", "--check").returncode, 0)

    def test_project_only_keys_ignored_at_user_scope(self):
        self.write(self.root / "user-config" / "coordinator" / "config.yaml",
                   "workspace_dir: /elsewhere\ncomment_checker: leak\nsubagent_model: opus\n")
        values = self.resolved()
        self.assertEqual(values["workspace_dir"], "")
        self.assertEqual(values["comment_checker"], "")
        self.assertEqual(values["subagent_model"], "opus")

    def test_precedence_env_over_project_over_user(self):
        self.write(self.root / "user-config" / "coordinator" / "config.yaml", "subagent_model: haiku\n")
        self.write(self.root / ".coordinator" / "config.yaml", "subagent_model: sonnet\n")
        self.assertEqual(self.resolved()["subagent_model"], "sonnet")
        self.assertEqual(self.resolved({"COORDINATOR_SUBAGENT_MODEL": "opus"})["subagent_model"], "opus")

    def test_missing_settings_file_fails_check(self):
        self.write(self.root / ".coordinator" / "config.yaml",
                   "workspace_dir: tmp/coordinator\nsettings_file: .coordinator/project-settings.md\n")
        check = self.run_script("resolve_config.py", "--check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("does not exist", check.stderr)
        self.write(self.root / ".coordinator" / "project-settings.md", "# Coordinator settings\n")
        self.assertEqual(self.run_script("resolve_config.py", "--check").returncode, 0)

    def test_register_script_is_found_beside_the_skill_or_through_the_override(self):
        found = self.run_script("resolve_config.py", "--register")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertTrue(Path(found.stdout.strip()).is_file())
        self.assertEqual(Path(found.stdout.strip()).name, "register.py")
        self.write(self.root / ".coordinator" / "config.yaml", "workspace_dir: tmp/coordinator\n")
        missing = {"COORDINATOR_REGISTER_SCRIPT": str(self.root / "nowhere" / "register.py")}
        self.assertEqual(self.run_script("resolve_config.py", "--register", env=missing).returncode, 1)
        check = self.run_script("resolve_config.py", "--check", env=missing)
        self.assertEqual(check.returncode, 1)
        self.assertIn("register script was not found", check.stderr)
        self.assertEqual(self.run_script("resolve_config.py", "--check").returncode, 0)

    def test_repair_keeps_existing_values(self):
        self.write(self.root / ".coordinator" / "config.yaml",
                   "workspace_dir: notes/missions\nsubagent_model: opus\n")
        out = self.run_script("configure.py", "--scope", "project", "--repair", "--non-interactive")
        self.assertEqual(out.returncode, 0, out.stderr)
        values = self.resolved()
        self.assertEqual(values["workspace_dir"], "notes/missions")
        self.assertEqual(values["subagent_model"], "opus")
        self.assertEqual(values["todo_skill"], "update-todos")

    def test_rejects_hash_in_value(self):
        out = self.run_script("configure.py", "--scope", "project", "--non-interactive",
                              "--comment-checker", "lint # all")
        self.assertEqual(out.returncode, 2)


if __name__ == "__main__":
    unittest.main()
