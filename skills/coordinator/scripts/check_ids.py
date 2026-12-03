#!/usr/bin/env python3
"""Find a mission's own bookkeeping ids in files that outlast the mission.

The coordinator numbers its tasks, rulings and findings (T2.1, R-04, F-07) and
names its briefs and reports after them. Those ids mean nothing once the
mission folder is gone, so they must not appear in a project artifact. This
script collects the ids the mission actually uses from its workspace notes and
reports each occurrence in the files given.

It matches real ids, not id-shaped text: a spec's own `R-A9` or a `T1` that the
mission never used is not reported. It cannot see process labels (sprints,
phases) or history wording; those take a reader.

Usage:
    check_ids.py --workspace <mission folder> [--extra <id>]... <file>...

Exit status: 0 nothing found, 1 at least one id found, 2 usage error.
Files that are not text are named on stderr and do not change the status.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

NOTE_FILES = (
    "00-INDEX.md", "10-now.md", "20-tasks.json", "30-decisions.md",
    "40-findings.json", "50-ideas.json", "60-out-of-scope.json", "70-log.md",
)
# The three lists are registers whose items are cited by prefix and register id.
LIST_PREFIXES = {"40-findings.json": "F", "50-ideas.json": "I", "60-out-of-scope.json": "O"}
# Task ids (T1, T2.1), candidates (C-07), gates (G-1) and the rulings,
# escalations, findings, ideas and out-of-scope entries (R-04, E-03, F-7, I-4, O-5).
ID_SHAPE = re.compile(r"(?<![\w.-])(?:T\d+(?:\.\d+)*|[CGREFIO]-\d+)(?![\w-]|\.\d)")


def read_text(path: Path) -> str | None:
    """Return the file's text, or None when it is unreadable or not text."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    return data.decode("utf-8", errors="replace")


def collect_ids(workspace: Path, extra: list[str]) -> list[str]:
    """Gather the ids this mission uses: note ids, file stems, the slug."""
    ids: set[str] = set()
    for name in NOTE_FILES:
        text = read_text(workspace / name)
        if text:
            ids.update(ID_SHAPE.findall(text))
    for name, prefix in LIST_PREFIXES.items():
        try:
            entries = json.loads(read_text(workspace / name) or "[]")
        except json.JSONDecodeError:
            continue
        for entry in entries if isinstance(entries, list) else []:
            if isinstance(entry, dict) and type(entry.get("id")) is int:
                ids.update(("%s-%d" % (prefix, entry["id"]), "%s-%02d" % (prefix, entry["id"])))
    for folder in ("briefs", "reports"):
        directory = workspace / folder
        if directory.is_dir():
            ids.update(p.stem for p in directory.iterdir() if p.is_file())
    ids.add(workspace.name)
    ids.update(extra)
    return sorted((i for i in ids if i.strip()), key=lambda i: (-len(i), i))


def build_pattern(ids: list[str], in_file_name: bool = False) -> re.Pattern[str]:
    """One alternation, longest id first, bounded so T1 does not match in T1.2 or T12.

    In running text a hyphen or dot next to the id means a different, longer
    name (`R-04-extended`). In a file name those characters are separators
    (`billing-T1.2.md`), so only letters and digits bound the id there.
    """
    body = "|".join(re.escape(i) for i in ids)
    if in_file_name:
        return re.compile(r"(?<![A-Za-z0-9])(?:" + body + r")(?![A-Za-z0-9]|\.\d)")
    return re.compile(r"(?<![\w.-])(?:" + body + r")(?![\w-]|\.\d)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report this mission's bookkeeping ids found in the given files.")
    parser.add_argument("--workspace", required=True,
                        help="the mission folder, <workspace_dir>/<mission-slug>")
    parser.add_argument("--extra", action="append", default=[],
                        help="one more string to look for, such as an agent id; repeatable")
    parser.add_argument("files", nargs="+", help="the files the mission changed")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).expanduser().resolve()
    if not workspace.is_dir():
        print(f"error: workspace not found: {workspace}", file=sys.stderr)
        return 2

    ids = collect_ids(workspace, args.extra)
    pattern = build_pattern(ids)
    name_pattern = build_pattern(ids, in_file_name=True)
    found = 0
    for name in args.files:
        path = Path(name).expanduser().resolve()
        if workspace == path or workspace in path.parents:
            continue  # ids belong in the workspace
        text = read_text(path)
        if text is None:
            print(f"not text or unreadable, not scanned: {name}", file=sys.stderr)
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for match in pattern.finditer(line):
                found += 1
                print(f"{name}:{number}: mission id '{match.group(0)}'")
        match = name_pattern.search(path.stem)
        if match:
            found += 1
            print(f"{name}: mission id '{match.group(0)}' in the file name")
    if found:
        print(f"{found} mission id(s) found; write the lasting fact instead "
              "(references/durable-writing.md).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
