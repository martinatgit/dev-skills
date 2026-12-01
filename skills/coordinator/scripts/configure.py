#!/usr/bin/env python3
"""Interactive configuration installer for the coordinator skill.

Two-scope writer:
    --scope user    -> writes ~/.config/coordinator/config.yaml (default)
    --scope project -> writes <project_root>/.coordinator/config.yaml

Project-only keys (workspace_dir, settings_file, purpose_docs,
comment_checker) describe one project's files and commands. The resolver
never reads them from the user layer, so a user-installed skill cannot leak
one project's workspace or checker into another.

Stdlib only. Idempotent. Mode 0600 on POSIX.

Usage:
    python3 scripts/configure.py --scope project
    python3 scripts/configure.py --scope user
    python3 scripts/configure.py --scope project --non-interactive --workspace-dir tmp/coordinator
    python3 scripts/configure.py --repair
    python3 scripts/configure.py --print
    python3 scripts/configure.py --path
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SKILL_NAME = "coordinator"
ENV_PREFIX = "COORDINATOR_"

# Empty defaults are deliberate: an empty workspace_dir triggers the first-use
# prompt; an empty optional key means "not configured, use the skill's
# documented fallback".
DEFAULTS: dict[str, str] = {
    "workspace_dir": "",
    "settings_file": "",
    "purpose_docs": "",
    "comment_checker": "",
    "coordinator_model": "",
    "subagent_model": "",
    "analysis_skill": "reason-through",
    "design_review_skill": "sanity-design-analysis",
    "expert_reviewers": (
        "formal-methods-agent, type-theory-agent, srs-agent, "
        "petri-net-theory-agent, debugger-agent"
    ),
    "todo_skill": "update-todos",
}

# Only keys listed here are filled from a suggestion in --non-interactive mode.
# settings_file stays empty unless given: it must name a file that exists.
PROMPT_SUGGESTIONS: dict[str, str] = {
    "workspace_dir": "tmp/coordinator",
}

PROMPTS: dict[str, str] = {
    "workspace_dir": "Workspace for mission notes (relative to project root; keep it git-ignored)",
    "settings_file": "Project settings file, Markdown (empty for none; e.g. .coordinator/project-settings.md)",
    "purpose_docs": "Purpose documents, comma-separated (empty: README.md)",
    "comment_checker": "Comment checker command run on changed source files (empty for none)",
    "coordinator_model": "Model the coordinator session must run on (empty: no requirement)",
    "subagent_model": "Model passed on every sub-agent launch (empty: host default)",
    "analysis_skill": "Skill the analyst uses",
    "design_review_skill": "Skill the design reviewer uses",
    "expert_reviewers": "Read-only expert reviewer agents, comma-separated",
    "todo_skill": "Project TODO skill that briefs forbid during a mission",
}

# Path-typed keys: expanded by the resolver and refused at the user layer.
PATH_KEYS: set[str] = {"workspace_dir", "settings_file"}

# Every key the user layer may not supply. Beyond the paths, these describe one
# project's documents and tooling.
PROJECT_ONLY_KEYS: set[str] = PATH_KEYS | {"purpose_docs", "comment_checker"}


def find_project_root(start: Path | None = None) -> Path | None:
    here = Path(__file__).resolve().parent
    helper = here / "find_project_root.py"
    cmd = [sys.executable, str(helper)]
    if start:
        cmd.extend(["--from", str(start)])
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except OSError:
        return None
    if out.returncode != 0:
        return None
    return Path(out.stdout.strip()) if out.stdout.strip() else None


def user_config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
    return Path(os.path.expanduser(base)) / SKILL_NAME / "config.yaml"


def project_config_path(project_root: Path) -> Path:
    return project_root / ("." + SKILL_NAME) / "config.yaml"


def _parse_yaml(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        s = line.split("#", 1)[0].rstrip()
        if not s or ":" not in s:
            continue
        k, _, v = s.partition(":")
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _format_yaml(values: dict[str, str], header_extras: list[str] | None = None) -> str:
    lines = [
        "# Configuration for the %s skill." % SKILL_NAME,
        "# Override any value with env var %s<UPPERCASE_KEY>." % ENV_PREFIX,
        "# Values must not contain '#': it always starts a comment.",
        *(header_extras or []),
        "",
    ]
    for k in DEFAULTS:
        lines.append("%s: %s" % (k, values.get(k, DEFAULTS[k])))
    return "\n".join(lines) + "\n"


def load_existing(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        return _parse_yaml(path.read_text(encoding="utf-8"))
    except OSError:
        return {}


def resolve(project_values: dict[str, str], user_values: dict[str, str]) -> dict[str, str]:
    """env -> project-local -> user (shareable keys only) -> defaults."""
    out: dict[str, str] = {}
    for k, default in DEFAULTS.items():
        env_v = os.environ.get(ENV_PREFIX + k.upper())
        if env_v:
            out[k] = env_v
        elif k in project_values and project_values[k]:
            out[k] = project_values[k]
        elif k not in PROJECT_ONLY_KEYS and k in user_values and user_values[k]:
            out[k] = user_values[k]
        else:
            out[k] = default
    return out


def prompt_for(key: str, current: str) -> str:
    label = PROMPTS.get(key, key)
    suggested = current or PROMPT_SUGGESTIONS.get(key, "")
    try:
        ans = input("%s [%s]: " % (label, suggested)).strip()
    except EOFError:
        return suggested
    return ans or suggested


def write(path: Path, values: dict[str, str], extras: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_format_yaml(values, extras), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scope", choices=["user", "project"], default="user")
    p.add_argument("--repair", action="store_true",
                   help="keep every value already set; prompt only for missing ones")
    p.add_argument("--print", dest="do_print", action="store_true",
                   help="print the effective configuration and exit")
    p.add_argument("--path", action="store_true",
                   help="print the config file path for --scope and exit")
    p.add_argument("--non-interactive", action="store_true")
    for k in DEFAULTS:
        p.add_argument("--" + k.replace("_", "-"), dest=k, default=None)
    args = p.parse_args()

    for k in DEFAULTS:
        v = getattr(args, k, None)
        if v is not None and ("#" in v or "\n" in v):
            print("error: --%s must not contain '#' or a newline." % k.replace("_", "-"),
                  file=sys.stderr)
            return 2

    proot = None
    if args.scope == "project":
        proot = find_project_root()
        if proot is None:
            print(
                "error: no project root found at or above the current directory.\n"
                "Run from inside the consuming project: workspace_dir is project-bound\n"
                "by design and cannot be set at user scope.",
                file=sys.stderr,
            )
            return 2
        target = project_config_path(proot)
    else:
        misplaced = sorted(k for k in PROJECT_ONLY_KEYS if getattr(args, k, None))
        if misplaced:
            print(
                "warning: %s are project-only keys. They will be written to user\n"
                "  config but the resolver IGNORES them there. Use --scope project."
                % ", ".join(misplaced),
                file=sys.stderr,
            )
        target = user_config_path()

    if args.path:
        print(target)
        return 0

    if args.do_print:
        # Run the resolver in its own process so project discovery starts at the
        # caller's cwd, exactly as at runtime.
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("resolve_config.py")), "--all"],
            capture_output=True, text=True, check=False,
        )
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                key, _, value = line.partition("=")
                print("%s: %s" % (key, value))
        return result.returncode

    existing = load_existing(target)
    print("Configuring %s (%s scope) at: %s" % (SKILL_NAME, args.scope, target))
    if not args.non_interactive:
        print("Press Enter to accept the bracketed value.\n")

    keys = list(DEFAULTS) if args.scope == "project" else [
        k for k in DEFAULTS if k not in PROJECT_ONLY_KEYS]
    new_values: dict[str, str] = {}
    for k in DEFAULTS:
        cli_v = getattr(args, k, None)
        current = existing.get(k, DEFAULTS[k])
        if cli_v is not None:
            new_values[k] = cli_v
        elif k not in keys or (args.repair and existing.get(k)):
            new_values[k] = current
        elif args.non_interactive:
            new_values[k] = current or PROMPT_SUGGESTIONS.get(k, "")
        else:
            new_values[k] = prompt_for(k, current)

    extras = ["# Scope: %s." % args.scope]
    write(target, new_values, extras)
    print("\nWrote %s (mode 0600 on POSIX)." % target)
    if proot is not None and new_values.get("settings_file"):
        settings = Path(os.path.expanduser(new_values["settings_file"]))
        if not settings.is_absolute():
            settings = proot / settings
        if not settings.exists():
            print("warning: settings_file %s does not exist yet; the coordinator will\n"
                  "  stop at setup until it does." % settings, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
