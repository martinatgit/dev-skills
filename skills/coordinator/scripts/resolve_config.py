#!/usr/bin/env python3
"""Resolve configuration values for the coordinator skill.

Resolution order (first match wins):
    1. Environment variable COORDINATOR_<UPPERCASE_KEY>
    2. <project_root>/.coordinator/config.yaml
    3. ~/.config/coordinator/config.yaml  (shareable keys only)
    4. Built-in default

The coordinator skips the shared `.agents/dev-skills.yaml` layer: its
workspace is scratch working memory, not documentation, so `docs_root` must
not move it. Project-only keys (workspace_dir, settings_file, purpose_docs,
comment_checker) are never read from the user layer.

Usage:
    python3 scripts/resolve_config.py <key>
    python3 scripts/resolve_config.py --all
    python3 scripts/resolve_config.py --project-root
    python3 scripts/resolve_config.py --check
    python3 scripts/resolve_config.py --register

The register script is not a config key: it is the `register` skill installed
beside this one, or the file named by COORDINATOR_REGISTER_SCRIPT.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import configure  # type: ignore  # noqa: E402

FIX_HINT = 'python3 "%s" --scope project --non-interactive' % (HERE / "configure.py")


def register_script() -> Path:
    """Where the register skill's script is expected: the env override, else the sibling skill."""
    override = os.environ.get("COORDINATOR_REGISTER_SCRIPT", "").strip()
    if override:
        return Path(os.path.expandvars(os.path.expanduser(override)))
    return HERE.parent.parent / "register" / "scripts" / "register.py"


def expand(value: str) -> str:
    return os.path.expandvars(os.path.expanduser(value))


def resolve_all() -> dict[str, str]:
    proot = configure.find_project_root()
    project_values = (configure.load_existing(configure.project_config_path(proot))
                      if proot else {})
    user_values = configure.load_existing(configure.user_config_path())
    raw = configure.resolve(project_values, user_values)
    return {k: (expand(v) if k in configure.PATH_KEYS and v else v)
            for k, v in raw.items()}


def check(resolved: dict[str, str]) -> list[str]:
    """Return blocking problems the coordinator must fix before setup."""
    proot = configure.find_project_root()
    if proot is None:
        return ["no project root found at or above %s; run from inside the project" % Path.cwd()]
    problems = []
    if not resolved["workspace_dir"]:
        problems.append("workspace_dir is not set. Fix: %s --workspace-dir tmp/coordinator"
                        % FIX_HINT)
    settings = resolved["settings_file"]
    if settings:
        path = Path(settings) if Path(settings).is_absolute() else proot / settings
        if not path.is_file():
            problems.append("settings_file %s does not exist. Create it or clear the key: "
                            "%s --settings-file ''" % (path, FIX_HINT))
    if not register_script().is_file():
        problems.append("the register script was not found at %s. Fix: install the 'register' skill "
                        "beside the coordinator, or set COORDINATOR_REGISTER_SCRIPT to its register.py"
                        % register_script())
    return problems


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("key", nargs="?")
    p.add_argument("--all", action="store_true")
    p.add_argument("--project-root", action="store_true")
    p.add_argument("--register", action="store_true",
                   help="print the path of the register script; exit 1 if it is missing")
    p.add_argument("--check", action="store_true",
                   help="exit 1 with one line per problem if setup cannot start")
    args = p.parse_args()

    if args.project_root:
        proot = configure.find_project_root()
        print(proot if proot else "")
        return 0 if proot else 1

    if args.register:
        print(register_script())
        return 0 if register_script().is_file() else 1

    resolved = resolve_all()

    if args.check:
        problems = check(resolved)
        for line in problems:
            print("coordinator: " + line, file=sys.stderr)
        if not problems:
            print("ok")
        return 1 if problems else 0

    if args.all:
        for k, v in resolved.items():
            print("%s=%s" % (k, v))
        return 0

    if not args.key:
        p.error("provide a key, or use --all / --check / --register / --project-root")

    if args.key not in resolved:
        print("unknown key: %s" % args.key, file=sys.stderr)
        print("known keys: %s" % ", ".join(resolved), file=sys.stderr)
        return 2

    print(resolved[args.key])
    return 0


if __name__ == "__main__":
    sys.exit(main())
