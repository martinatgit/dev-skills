#!/usr/bin/env python3
"""Bump the library's version: one number, one commit, one tag.

The version is `metadata.version` of `.claude-plugin/marketplace.json`, and
the same number is repeated as `version` in `.claude-plugin/plugin.json`.
This script writes the new number to both, commits those files alone as
"chore: bump version to X.Y.Z", and tags the commit `vX.Y.Z`. Nothing is
pushed unless you ask.

Usage:
    python3 scripts/bump-version.py                 # show the current version
    python3 scripts/bump-version.py patch           # 0.1.1 -> 0.1.2
    python3 scripts/bump-version.py minor           # 0.1.1 -> 0.2.0
    python3 scripts/bump-version.py major           # 0.1.1 -> 1.0.0
    python3 scripts/bump-version.py 0.3.0           # set it outright
    python3 scripts/bump-version.py patch --push    # also push the branch and the tag
    python3 scripts/bump-version.py minor --dry-run # say what would happen, change nothing
    python3 scripts/bump-version.py patch --no-tag  # commit without a tag
    python3 scripts/bump-version.py --check         # exit 1 unless tag v<version> exists

Other uncommitted work is left alone: only the manifests are committed. The
script refuses to run when a manifest has uncommitted changes, when the two
manifests disagree, when the new version is not higher than the current one,
or when the tag exists.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

MANIFEST = Path(".claude-plugin") / "marketplace.json"
PLUGIN_MANIFEST = Path(".claude-plugin") / "plugin.json"  # optional; kept at the same version
VERSION_LINE = re.compile(r'("version"\s*:\s*")(\d+\.\d+\.\d+)(")')
PARTS = ("major", "minor", "patch")


class BumpError(Exception):
    """A reason not to bump; reported on stderr with exit status 2."""


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    if check and result.returncode != 0:
        raise BumpError("git %s failed: %s" % (" ".join(args), result.stderr.strip() or result.stdout.strip()))
    return result


def read_version(manifest: Path) -> str:
    if not manifest.is_file():
        raise BumpError("no manifest at %s; run from the repository, or pass --repo-root" % manifest)
    try:
        version = json.loads(manifest.read_text(encoding="utf-8"))["metadata"]["version"]
    except (json.JSONDecodeError, KeyError, TypeError) as err:
        raise BumpError("%s has no readable metadata.version (%s)" % (manifest, err))
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(version)):
        raise BumpError("the current version %r is not of the form X.Y.Z" % version)
    return version


def read_plugin_version(plugin: Path) -> str | None:
    """The plugin manifest's version, or None when the repository has no plugin manifest."""
    if not plugin.is_file():
        return None
    try:
        return str(json.loads(plugin.read_text(encoding="utf-8"))["version"])
    except (json.JSONDecodeError, KeyError, TypeError) as err:
        raise BumpError("%s has no readable version (%s)" % (plugin, err))


def as_numbers(version: str) -> tuple[int, int, int]:
    major, minor, patch = (int(n) for n in version.split("."))
    return major, minor, patch


def next_version(current: str, target: str) -> str:
    """`target` is major, minor, patch or an explicit X.Y.Z higher than `current`."""
    major, minor, patch = as_numbers(current)
    if target == "major":
        return "%d.0.0" % (major + 1)
    if target == "minor":
        return "%d.%d.0" % (major, minor + 1)
    if target == "patch":
        return "%d.%d.%d" % (major, minor, patch + 1)
    if not re.fullmatch(r"\d+\.\d+\.\d+", target):
        raise BumpError("%r is not major, minor, patch or a version of the form X.Y.Z" % target)
    if as_numbers(target) <= as_numbers(current):
        raise BumpError("%s is not higher than the current version %s" % (target, current))
    return target


def write_version(manifest: Path, current: str, new: str) -> None:
    """Replace the number in place, keeping the file's formatting."""
    text = manifest.read_text(encoding="utf-8")
    matches = [m for m in VERSION_LINE.finditer(text) if m.group(2) == current]
    if len(matches) != 1:
        raise BumpError("expected exactly one \"version\": \"%s\" in %s, found %d; edit it by hand"
                        % (current, manifest, len(matches)))
    match = matches[0]
    manifest.write_bytes((text[:match.start(2)] + new + text[match.end(2):]).encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", nargs="?", metavar="major|minor|patch|X.Y.Z",
                        help="what to bump, or the version to set; omit to show the current version")
    parser.add_argument("--push", action="store_true", help="push the branch and the tag to origin")
    parser.add_argument("--no-tag", action="store_true", help="commit without creating a tag")
    parser.add_argument("--dry-run", action="store_true", help="say what would happen; change nothing")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 unless the tag for the current version exists")
    parser.add_argument("--repo-root", default=None, help="the repository (default: this script's)")
    args = parser.parse_args(argv)

    root = Path(args.repo_root).resolve() if args.repo_root else Path(__file__).resolve().parent.parent
    manifest = root / MANIFEST
    try:
        current = read_version(manifest)
        plugin = root / PLUGIN_MANIFEST
        plugin_version = read_plugin_version(plugin)
        if plugin_version is not None and plugin_version != current:
            raise BumpError("the manifests disagree: %s says %s, %s says %s; make them equal by hand first"
                            % (MANIFEST.as_posix(), current, PLUGIN_MANIFEST.as_posix(), plugin_version))
        files = [MANIFEST] + ([PLUGIN_MANIFEST] if plugin_version is not None else [])
        names = " and ".join(f.as_posix() for f in files)
        if args.check:
            if git(root, "tag", "--list", "v" + current).stdout.strip():
                print("ok: version %s is tagged v%s" % (current, current))
                return 0
            print("version %s has no tag v%s; tag it with: git tag -a v%s -m v%s"
                  % (current, current, current, current), file=sys.stderr)
            return 1
        if not args.target:
            print(current)
            return 0

        new = next_version(current, args.target)
        tag = "v" + new
        if git(root, "status", "--porcelain", "--", *[str(f) for f in files]).stdout.strip():
            raise BumpError("uncommitted changes in %s; commit or discard them first" % names)
        if not args.no_tag and git(root, "tag", "--list", tag).stdout.strip():
            raise BumpError("the tag %s already exists" % tag)
        branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()

        steps = ["set the version in %s: %s -> %s" % (names, current, new),
                 "commit only that on %s: chore: bump version to %s" % (branch, new)]
        if not args.no_tag:
            steps.append("create the tag %s" % tag)
        if args.push:
            steps.append("push %s%s to origin" % (branch, "" if args.no_tag else " and " + tag))
        if args.dry_run:
            print("would:\n  " + "\n  ".join(steps) + "\nnothing was changed")
            return 0

        originals = {f: (root / f).read_bytes() for f in files}
        try:
            for f in files:
                write_version(root / f, current, new)
            git(root, "commit", "-m", "chore: bump version to %s" % new, "--", *[str(f) for f in files])
        except BumpError:
            for f, content in originals.items():  # leave the tree as it was
                (root / f).write_bytes(content)
            raise
        if not args.no_tag:
            git(root, "tag", "-a", tag, "-m", tag)
        print("%s -> %s: committed on %s%s" % (current, new, branch, "" if args.no_tag else ", tagged " + tag))
        if args.push:
            git(root, "push", "origin", branch)
            if not args.no_tag:
                git(root, "push", "origin", tag)
            print("pushed %s%s to origin" % (branch, "" if args.no_tag else " and " + tag))
        else:
            print("not pushed; push with: git push origin %s%s" % (branch, "" if args.no_tag else " " + tag))
        return 0
    except BumpError as err:
        print("bump-version: %s" % err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
