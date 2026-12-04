#!/usr/bin/env python3
"""Manage a register: a list of items kept as a JSON array of objects.

The file is the whole truth and holds nothing else:

    [
      {"id": 1, "title": "Migrate billing export", "status": "open"},
      {"id": 2, "title": "Update refund policy", "status": "done"}
    ]

Order is the array order. Columns are the keys, and every object has the same
keys. `id` is assigned here, is unique, and survives every move, sort and edit.

Usage:
    register.py FILE COMMAND [arguments]

Run `register.py FILE COMMAND --help` for one command, or see the skill's
SKILL.md for the command table.

Exit status: 0 done; 1 nothing matched, nothing left, or `check` found
problems; 2 a usage or data error (nothing was written).
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import difflib
import io
import json
import os
from pathlib import Path
import re
import shlex
import sys
import time

try:  # the operating system's file lock: msvcrt on Windows, fcntl elsewhere
    import msvcrt
except ImportError:
    msvcrt = None
    import fcntl

FUZZY_CUTOFF = 0.75  # how alike a word must be to a keyword to count as a near spelling
LOCK_WAIT_SECONDS = 30  # how long a command waits for other commands on the same register
CELL_WIDTH = 60
NOT_IN_BATCH = ("init", "cp", "mv", "check", "batch")


class RegisterError(Exception):
    """A problem the caller can fix; reported on stderr with exit status 2."""


class UsageError(RegisterError):
    """A malformed command line; the message is complete and already prefixed."""


class BatchError(RegisterError):
    """One action of a batch failed, so none of the batch was applied."""

    def __init__(self, status: int, label: str, reason: str):
        super().__init__("%s failed: %s\nThe batch was abandoned and none of its actions was "
                         "applied. Nothing was changed." % (label, reason))
        self.status = status


# ---------------------------------------------------------------- storage

def try_os_lock(handle: int) -> bool:
    """Take the operating system's exclusive lock on an open file, without waiting."""
    try:
        if msvcrt:
            os.lseek(handle, 0, os.SEEK_SET)
            msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


class Lock:
    """The register's mutex: one writer at a time, across processes.

    The mutex is the operating system's exclusive lock on `<file>.lock`, a
    file beside the register. It cannot live inside the JSON: taking it there
    would mean reading the file and writing it back, and two runs can both
    read "free" before either writes "taken". The operating system grants its
    lock to exactly one process, and takes it back when that process ends,
    even by a crash, so a lock is never left behind.

    The lock file is removed on release. A waiter that obtained the lock on a
    file removed in the meantime notices (the path no longer leads to the file
    it holds) and starts again, so two processes never hold "the" lock on two
    different files. Several paths are taken in sorted order, so two commands
    that need the same two registers cannot block each other for ever.
    """

    def __init__(self, paths):
        wanted = {p.with_name(p.name + ".lock") for p in paths}
        active = {SESSION.path.with_name(SESSION.path.name + ".lock")} if SESSION else set()
        self.locks = sorted(wanted - active)  # a batch already holds its register's lock
        self.held: list[tuple[Path, int]] = []

    def take(self, lock: Path) -> int | None:
        """One attempt; the open handle when the lock is ours, else None."""
        try:
            handle = os.open(str(lock), os.O_CREAT | os.O_RDWR, 0o600)
        except PermissionError:  # the file is being removed by its last holder (Windows)
            return None
        if try_os_lock(handle):
            try:
                if msvcrt or os.fstat(handle).st_ino == os.stat(str(lock)).st_ino:
                    return handle
            except OSError:
                pass  # removed after we opened it: the lock we hold guards nothing
        os.close(handle)
        return None

    def __enter__(self):
        for lock in self.locks:
            register = lock.with_name(lock.name[:-len(".lock")])
            if not lock.parent.is_dir():
                raise RegisterError("no register at %s; create it with: register.py %s init"
                                    % (register, register))
            deadline = time.time() + LOCK_WAIT_SECONDS
            while True:
                handle = self.take(lock)
                if handle is not None:
                    self.held.append((lock, handle))
                    break
                if time.time() > deadline:
                    self.__exit__(None, None, None)
                    raise RegisterError(
                        "%s stayed in use by another register command for %s seconds. "
                        "Nothing was changed; run the command again"
                        % (register.name, LOCK_WAIT_SECONDS))
                time.sleep(0.02)
        return self

    def __exit__(self, *exc):
        for lock, handle in reversed(self.held):
            try:
                if msvcrt:  # an open file cannot be removed: release, then remove
                    os.lseek(handle, 0, os.SEEK_SET)
                    msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
                    os.close(handle)
                    os.unlink(str(lock))
                else:  # remove while still holding, so no waiter locks a doomed file unnoticed
                    os.unlink(str(lock))
                    os.close(handle)
            except OSError:
                try:
                    os.close(handle)
                except OSError:
                    pass
        self.held = []


class Session:
    """A batch in progress: the register in memory, written once at the end."""

    def __init__(self, path: Path, items: list[dict]):
        self.path = path
        self.items = items
        self.changed = False


SESSION: Session | None = None


def read_file(path: Path) -> str:
    for attempt in range(40):
        try:
            return path.read_text(encoding="utf-8")
        except PermissionError:  # a writer is swapping the file in at this instant (Windows)
            if attempt == 39:
                raise
            time.sleep(0.05)
    return ""


def load_raw(path: Path):
    if not path.is_file():
        raise RegisterError("no register at %s; create it with: register.py %s init"
                            % (path, path))
    try:
        return json.loads(read_file(path) or "null")
    except json.JSONDecodeError as err:
        raise RegisterError("%s is not valid JSON (%s); restore it or fix the syntax"
                            % (path, err))


def problems_in(data) -> list[str]:
    """Describe everything that keeps `data` from being a well-formed register."""
    if not isinstance(data, list):
        return ["the file is not a JSON array"]
    found, seen = [], set()
    columns = columns_of([i for i in data if isinstance(i, dict)])
    for position, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            found.append("entry %d is not an object" % position)
            continue
        ident = item.get("id")
        if type(ident) is not int:
            found.append("entry %d has no whole-number id" % position)
        elif ident in seen:
            found.append("entry %d repeats id %d" % (position, ident))
        else:
            seen.add(ident)
        missing = [c for c in columns if c not in item]
        if missing:
            found.append("entry %d (id %s) lacks: %s" % (position, ident, ", ".join(missing)))
    return found


def load(path: Path) -> list[dict]:
    """Return the items, refusing a file whose entries or ids are unsound."""
    if SESSION and SESSION.path == path:
        return SESSION.items
    data = load_raw(path)
    blocking = [p for p in problems_in(data) if "lacks:" not in p]
    if blocking:
        raise RegisterError("%s is damaged (%s). Inspect with: register.py %s check ; "
                            "mend with: register.py %s check --repair"
                            % (path, "; ".join(blocking[:3]), path, path))
    return data


def columns_of(items: list[dict]) -> list[str]:
    """Every key in use, `id` first, the rest in order of first appearance."""
    columns = ["id"]
    for item in items:
        for key in item:
            if key not in columns:
                columns.append(key)
    return columns


def save(path: Path, items: list[dict], columns: list[str] | None = None) -> None:
    """Write every item with the same keys in the same order, atomically."""
    columns = columns or columns_of(items)
    uniform = [{c: item.get(c, "") for c in columns} for item in items]
    if SESSION and SESSION.path == path:  # inside a batch: keep it in memory until the end
        SESSION.items, SESSION.changed = uniform, True
        return
    text = json.dumps(uniform, indent=2, ensure_ascii=False) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(text.encode("utf-8"))
    for attempt in range(20):
        try:
            os.replace(str(temporary), str(path))
            return
        except PermissionError:  # a reader holds the file open for a moment (Windows)
            if attempt == 19:
                raise
            time.sleep(0.05)


# ---------------------------------------------------------------- selection

def parse_assignments(pairs: list[str]) -> dict:
    """`key=text` gives a string; `key:=json` gives a number, boolean or list."""
    values = {}
    for pair in pairs:
        if "=" not in pair:
            raise RegisterError("%r is not a key=value pair. Write each value as key=value, and put "
                                "quotes around a value with spaces: note=\"two words\"" % pair)
        if ":=" in pair and pair.index(":=") < pair.index("="):
            key, raw = pair.split(":=", 1)
            try:
                value = json.loads(raw)
            except json.JSONDecodeError:
                raise RegisterError("%r: the part after := must be JSON, such as 3, true or "
                                    "[\"a\"]; for plain text use %s=%s" % (pair, key, raw))
        else:
            key, value = pair.split("=", 1)
        key = key.strip()
        if key == "id":
            raise RegisterError("id is assigned by the register and cannot be set")
        check_column_name(key, pair)
        values[key] = value
    return values


def check_column_name(name: str, source: str | None = None) -> None:
    """A column name is one word, so that key=value and --where stay unambiguous."""
    if not name or not re.fullmatch(r"[^\s=!~,:]+", name):
        raise RegisterError(
            "%r is not a usable column name%s. Use one word without spaces or any of = ! ~ , : "
            "such as blocked_by" % (name, " (in %r)" % source if source else ""))


def split_args(args: list[str]) -> tuple[list[str], list[str]]:
    """Separate id expressions from key=value assignments."""
    ids = [a for a in args if "=" not in a]
    pairs = [a for a in args if "=" in a]
    return ids, pairs


def text_of(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def parse_where(conditions: list[str], columns: list[str]):
    """Each condition is key=value, key!=value or key~part; all must hold."""
    tests = []
    for condition in conditions:
        places = [(condition.find(o), o) for o in ("!=", "~", "=") if o in condition]
        if not places:
            raise RegisterError("--where %r needs key=value, key!=value or key~part" % condition)
        _, operator = min(places)  # the first operator wins; "!=" starts before its "="
        key, wanted = condition.split(operator, 1)
        key = key.strip()
        if key not in columns:
            raise RegisterError("--where: no column %r; columns are: %s"
                                % (key, ", ".join(columns)))
        tests.append((key, operator, wanted))

    def matches(item: dict) -> bool:
        for key, operator, wanted in tests:
            actual = text_of(item.get(key, ""))
            if operator == "=" and actual != wanted:
                return False
            if operator == "!=" and actual == wanted:
                return False
            if operator == "~" and wanted.casefold() not in actual.casefold():
                return False
        return True
    return matches


def parse_ids(expressions: list[str], items: list[dict]) -> list[int]:
    """`3`, `1,3`, `5-8` and `all`, in any mix; unknown ids are an error."""
    known = [item["id"] for item in items]
    wanted: list[int] = []
    for expression in expressions:
        for part in expression.split(","):
            part = part.strip()
            if not part:
                continue
            if part == "all":
                wanted.extend(known)
            elif re.fullmatch(r"\d+-\d+", part):
                low, high = (int(n) for n in part.split("-", 1))
                if low > high:
                    raise RegisterError("the range %s runs backwards; write it as %d-%d"
                                        % (part, high, low))
                wanted.extend(i for i in known if low <= i <= high)
            elif part.isdigit():
                wanted.append(int(part))
            else:
                raise RegisterError(
                    "%r is not an id. Name items by id (3), several ids (1,4), a range (5-8) or "
                    "'all', or select them with --where key=value. To find an id from a keyword "
                    "use: find <keyword>. If %r is part of a value, put the whole value in "
                    "quotes: key=\"two words\"" % (part, part))
    missing = sorted(set(wanted) - set(known))
    if missing:
        raise RegisterError("no item with id %s" % ", ".join(str(i) for i in missing))
    return list(dict.fromkeys(wanted))


def select(args, items: list[dict], required: bool = True) -> list[dict]:
    """The items named by id, or matched by --where, in register order."""
    ids = getattr(args, "ids", None) or []
    where = getattr(args, "where", None) or []
    if not ids and not where:
        if required:
            raise RegisterError("name the items: ids such as 3 or 1,4-6, 'all', or --where key=value")
        return list(items)
    chosen = list(items)
    if ids:
        wanted = set(parse_ids(ids, items))
        chosen = [i for i in chosen if i["id"] in wanted]
    if where:
        matches = parse_where(where, columns_of(items))
        chosen = [i for i in chosen if matches(i)]
    return chosen


def next_id(items: list[dict]) -> int:
    return max((item["id"] for item in items), default=0) + 1


def id_list(items: list[dict]) -> str:
    return ",".join(str(item["id"]) for item in items)


# ---------------------------------------------------------------- output

def cell(value, full: bool) -> str:
    text = " ".join(text_of(value).split())
    if not full and len(text) > CELL_WIDTH:
        text = text[:CELL_WIDTH - 1] + "…"
    return text


def print_rows(items: list[dict], columns: list[str], full: bool) -> None:
    print(" | ".join(columns))
    for item in items:
        print(" | ".join(cell(item.get(c, ""), full) for c in columns))


def pick_columns(spec: str | None, columns: list[str]) -> list[str]:
    if not spec:
        return columns
    chosen = [c.strip() for c in spec.split(",") if c.strip()]
    unknown = [c for c in chosen if c not in columns]
    if unknown:
        raise RegisterError("no column %s; columns are: %s"
                            % (", ".join(unknown), ", ".join(columns)))
    return (["id"] if "id" not in chosen else []) + chosen


def print_json(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- commands

def cmd_init(args, path: Path) -> int:
    if path.exists():
        raise RegisterError("%s already exists; it was left unchanged" % path)
    path.parent.mkdir(parents=True, exist_ok=True)
    save(path, [])
    print("created %s; the first item you add defines the columns" % path)
    return 0


def read_stdin() -> str:
    """Standard input as text, read as UTF-8 whatever the system's own encoding is.

    Left to itself, Python decodes piped input with the locale's encoding, which
    on Windows is a legacy code page: UTF-8 text would be stored as mojibake. A
    leading byte-order mark, as some shells add when piping, is dropped.
    """
    raw = getattr(sys.stdin, "buffer", None)
    if raw is None:  # standard input was replaced by a text stream
        return sys.stdin.read().lstrip("﻿")
    try:
        return raw.read().decode("utf-8-sig")
    except UnicodeDecodeError as err:
        raise RegisterError("standard input is not UTF-8 text (%s). Save or pipe it as UTF-8 "
                            "and run the command again" % err)


def read_new_items(args) -> list[dict]:
    if args.json:
        try:
            data = json.loads(read_stdin())
        except json.JSONDecodeError as err:
            raise RegisterError("standard input is not valid JSON (%s)" % err)
        data = data if isinstance(data, list) else [data]
        if not data or not all(isinstance(i, dict) for i in data):
            raise RegisterError("--json expects one object or an array of objects on standard input")
        for item in data:
            for key in item:
                check_column_name(key)
        return [{k: v for k, v in item.items() if k != "id"} for item in data]
    if not args.pairs:
        raise RegisterError("give the item's values as key=value, or pipe objects in with --json")
    return [parse_assignments(args.pairs)]


def insert_position(args, items: list[dict], moving=frozenset()) -> int:
    """Index in `items` (which excludes the moving ones) where new entries go."""
    if getattr(args, "first", False):
        return 0
    for name, offset in (("before", 0), ("after", 1)):
        anchor = getattr(args, name, None)
        if anchor is not None:
            if anchor in moving:
                raise RegisterError("item %d is being moved and cannot be its own anchor" % anchor)
            for index, item in enumerate(items):
                if item["id"] == anchor:
                    return index + offset
            raise RegisterError("no item with id %d" % anchor)
    position = getattr(args, "to", None)
    if position is not None:
        if position < 1:
            raise RegisterError("--to counts positions from 1")
        return min(position - 1, len(items))
    return len(items)


def cmd_add(args, path: Path) -> int:
    new_items = read_new_items(args)
    with Lock([path]):
        items = load(path)
        columns = columns_of(items)
        new_keys = [k for item in new_items for k in item if k not in columns]
        if items and new_keys and not args.new_columns:
            raise RegisterError(
                "no column %s; columns are: %s. Check the spelling, or add the column first "
                "(col add NAME), or repeat with --new-columns"
                % (", ".join(dict.fromkeys(new_keys)), ", ".join(columns)))
        index = insert_position(args, items)
        ident = next_id(items)
        added = []
        for offset, values in enumerate(new_items):
            added.append(dict({"id": ident + offset}, **values))
        items[index:index] = added
        save(path, items)
    print("added %s (%d item(s) in the register)" % (id_list(added), len(items)))
    return 0


def cmd_get(args, path: Path) -> int:
    chosen = select(args, load(path))
    if not chosen:
        print("nothing matched", file=sys.stderr)
        return 1
    print_json(chosen[0] if len(chosen) == 1 else chosen)
    return 0


def cmd_set(args, path: Path) -> int:
    args.ids, pairs = split_args(args.targets)
    values = parse_assignments(pairs)
    if not values:
        raise RegisterError("give at least one key=value to set")
    with Lock([path]):
        items = load(path)
        columns = columns_of(items)
        unknown = [k for k in values if k not in columns]
        if unknown:
            raise RegisterError("no column %s; columns are: %s. Check the spelling, or add it "
                                "with: col add %s" % (", ".join(unknown), ", ".join(columns), unknown[0]))
        chosen = select(args, items)
        if not chosen:
            print("nothing matched; nothing changed", file=sys.stderr)
            return 1
        for item in chosen:
            item.update(values)
        save(path, items)
    print("set %s on %d item(s): %s" % (", ".join(values), len(chosen), id_list(chosen)))
    return 0


def cmd_col(args, path: Path) -> int:
    if args.action == "list":
        print(", ".join(columns_of(load(path))))
        return 0
    with Lock([path]):
        items = load(path)
        columns = columns_of(items)
        names = args.names
        if "id" in names:
            raise RegisterError("id is the register's own column and cannot be changed")
        if not items:
            raise RegisterError("the register is empty and an empty array cannot hold columns; "
                                "add the first item with its values instead")
        if args.action == "add":
            if not names:
                raise RegisterError("col add needs at least one column name")
            existing = [n for n in names if n in columns]
            if existing:
                raise RegisterError("column %s already exists" % ", ".join(existing))
            for name in names:
                check_column_name(name)
            try:
                default = json.loads(args.default_json) if args.default_json else (args.default or "")
            except json.JSONDecodeError:
                raise RegisterError("--default-json must be JSON, such as 0, false or []")
            for item in items:
                for name in names:
                    item[name] = default
            message = "added column %s to %d item(s)" % (", ".join(names), len(items))
        elif args.action == "rename":
            if len(names) != 2:
                raise RegisterError("col rename needs the old and the new name")
            old, new = names
            check_column_name(new)
            if old not in columns:
                raise RegisterError("no column %r; columns are: %s" % (old, ", ".join(columns)))
            if new in columns:
                raise RegisterError("column %r already exists" % new)
            items = [{(new if k == old else k): v for k, v in item.items()} for item in items]
            message = "renamed column %s to %s" % (old, new)
        else:  # drop
            unknown = [n for n in names if n not in columns]
            if unknown or not names:
                raise RegisterError("no column %s; columns are: %s"
                                    % (", ".join(unknown) or "named", ", ".join(columns)))
            for item in items:
                for name in names:
                    item.pop(name, None)
            message = "dropped column %s from %d item(s)" % (", ".join(names), len(items))
        save(path, items)
    print(message)
    return 0


def cmd_list(args, path: Path) -> int:
    items = load(path)
    chosen = select(args, items, required=False)
    shown = chosen[:args.limit] if args.limit else chosen
    if args.json:
        print_json(shown)
        return 0
    if shown:
        print_rows(shown, pick_columns(args.cols, columns_of(items)), args.full)
    more = " (showing the first %d)" % len(shown) if len(shown) < len(chosen) else ""
    print("%d of %d item(s)%s" % (len(chosen), len(items), more))
    return 0


def cmd_count(args, path: Path) -> int:
    items = load(path)
    chosen = select(args, items, required=False)
    if args.by:
        if args.by not in columns_of(items):
            raise RegisterError("no column %r; columns are: %s"
                                % (args.by, ", ".join(columns_of(items))))
        groups: dict[str, int] = {}
        for item in chosen:
            key = text_of(item.get(args.by, "")) or "(empty)"
            groups[key] = groups.get(key, 0) + 1
        for key, number in groups.items():
            print("%s: %d" % (key, number))
    print("%d of %d item(s)" % (len(chosen), len(items)))
    return 0


def cmd_next(args, path: Path) -> int:
    if not args.set:
        chosen = select(args, load(path), required=False)
        if not chosen:
            print("none left")
            return 1
        print_json(chosen[0])
        print("%d left, this one included" % len(chosen), file=sys.stderr)
        return 0
    # Taking an item: find it and mark it in one locked step, so that two
    # agents asking at the same moment never receive the same item.
    values = parse_assignments(args.set)
    with Lock([path]):
        items = load(path)
        columns = columns_of(items)
        unknown = [k for k in values if k not in columns]
        if unknown:
            raise RegisterError("no column %s; columns are: %s. Check the spelling, or add it "
                                "with: col add %s" % (", ".join(unknown), ", ".join(columns), unknown[0]))
        chosen = select(args, items, required=False)
        if not chosen:
            print("none left")
            return 1
        chosen[0].update(values)
        save(path, items)
    print_json(chosen[0])
    print("taken: set %s on item %d; %d more matched" % (", ".join(values), chosen[0]["id"], len(chosen) - 1),
          file=sys.stderr)
    return 0


def read_actions(args) -> list[tuple[str, list[str]]]:
    """The batch's actions as (text, words): from the arguments, else one per line of input."""
    lines = args.actions or read_stdin().splitlines()
    actions = []
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        try:
            actions.append((text, shlex.split(text)))
        except ValueError as err:
            raise RegisterError("action %d (%s) cannot be read: %s. Close every quote"
                                % (len(actions) + 1, text, str(err).lower()))
    if not actions:
        raise RegisterError("the batch is empty. Give each action as one quoted argument, or one "
                            "per line on standard input")
    return actions


def cmd_batch(args, path: Path) -> int:
    """Run several actions as one step: in order, uninterrupted, and all or none."""
    global SESSION
    actions = read_actions(args)
    parser = build_parser()
    parsed = []
    for number, (text, words) in enumerate(actions, start=1):
        label = "action %d of %d (%s)" % (number, len(actions), text)
        try:
            action = parser.parse_args([str(path)] + words)
        except UsageError as err:
            raise BatchError(2, label, str(err).replace("register: ", "", 1).rstrip())
        if action.command in NOT_IN_BATCH:
            raise BatchError(2, label, "'%s' cannot be part of a batch; run it as a command of its own"
                             % action.command)
        if action.command == "add" and action.json:
            raise BatchError(2, label, "add --json cannot be part of a batch; write one add action "
                             "per item")
        parsed.append((label, action))

    results = []
    with Lock([path]):
        session = Session(path, load(path))
        SESSION = session
        try:
            for label, action in parsed:
                out, err = io.StringIO(), io.StringIO()
                try:
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        status = action.handler(action, path)
                except RegisterError as problem:
                    raise BatchError(2, label, str(problem))
                said = (out.getvalue() + err.getvalue()).strip()
                if status:
                    raise BatchError(status, label, said or "it did not complete")
                results.append(said)
        finally:
            SESSION = None
        if session.changed:
            save(path, session.items)
    for number, said in enumerate(results, start=1):
        print("%d: %s" % (number, said) if "\n" not in said else "%d:\n%s" % (number, said))
    print("batch done: %d action(s) applied%s"
          % (len(results), "" if session.changed else "; the register was not changed"))
    return 0


def words_of(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.casefold())


def keyword_score(keyword: str, words: list[str], text: str) -> float:
    """1 for a whole word, 0.9 for a part of the text, less for a near spelling, else 0."""
    if keyword in words:
        return 1.0
    if keyword in text:
        return 0.9
    best = 0.0
    for word in set(words):
        if abs(len(word) - len(keyword)) <= 2:
            best = max(best, difflib.SequenceMatcher(None, keyword, word).ratio())
    return best * 0.8 if best >= FUZZY_CUTOFF else 0.0


def cmd_find(args, path: Path) -> int:
    """Rank items by how many keywords they hold, tolerating partial words and typos."""
    items = load(path)
    columns = columns_of(items)
    searched = pick_columns(args.cols, columns)[1:] if args.cols else columns[1:]
    keywords = list(dict.fromkeys(w for k in args.keywords for w in words_of(k)))
    if not keywords:
        raise RegisterError("give at least one keyword of letters or digits")
    matches = select(args, items, required=False) if args.where else items
    ranked = []
    for position, item in enumerate(matches):
        text = " ".join(text_of(item.get(c, "")) for c in searched).casefold()
        scores = [keyword_score(k, words_of(text), text) for k in keywords]
        hits = sum(1 for s in scores if s)
        if hits and (hits == len(keywords) or not args.all):
            ranked.append((-hits, -sum(scores), position, item))
    ranked.sort(key=lambda entry: entry[:3])
    if not ranked:
        print("nothing found for: %s" % " ".join(keywords))
        return 1
    shown = [entry[3] for entry in ranked[:args.limit]]
    if args.json:
        print_json(shown)
    else:
        print_rows(shown, columns, args.full)
    complete = sum(1 for entry in ranked if -entry[0] == len(keywords))
    note = "" if len(keywords) == 1 else "; %d with every keyword" % complete
    more = " (showing the best %d)" % len(shown) if len(shown) < len(ranked) else ""
    print("%d of %d item(s) found, best first%s%s" % (len(ranked), len(items), note, more),
          file=sys.stderr if args.json else sys.stdout)
    return 0


def cmd_move(args, path: Path) -> int:
    if not (args.first or args.last or args.to or args.before is not None or args.after is not None):
        raise RegisterError("say where to: --first, --last, --to N, --before ID or --after ID")
    with Lock([path]):
        items = load(path)
        chosen = select(args, items)
        if not chosen:
            print("nothing matched; nothing changed", file=sys.stderr)
            return 1
        moving = {item["id"] for item in chosen}
        rest = [item for item in items if item["id"] not in moving]
        index = insert_position(args, rest, frozenset(moving))
        rest[index:index] = chosen
        save(path, rest, columns_of(items))
    print("moved %s to position %d" % (id_list(chosen), index + 1))
    return 0


def sort_key(column: str, items: list[dict]):
    values = [item.get(column, "") for item in items]
    present = [v for v in values if v not in ("", None)]

    def number(value):
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            return value
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    numeric = bool(present) and all(number(v) is not None for v in present)

    def key(item):
        value = item.get(column, "")
        if value in ("", None):
            return (1, 0, "")  # empty values sort last
        return (0, number(value), "") if numeric else (0, 0, text_of(value).casefold())
    return key


def cmd_sort(args, path: Path) -> int:
    with Lock([path]):
        items = load(path)
        columns = columns_of(items)
        if args.by not in columns:
            raise RegisterError("no column %r; columns are: %s" % (args.by, ", ".join(columns)))
        key = sort_key(args.by, items)
        filled = [i for i in items if key(i)[0] == 0]
        empty = [i for i in items if key(i)[0] == 1]
        filled.sort(key=key, reverse=args.desc)
        save(path, filled + empty, columns)
    print("sorted %d item(s) by %s%s" % (len(items), args.by, ", descending" if args.desc else ""))
    return 0


def cmd_transfer(args, path: Path) -> int:
    """cp and mv: put the chosen items at the end of another register."""
    target = Path(args.dest).expanduser()
    if target.resolve() == path.resolve():
        raise RegisterError("source and destination are the same file; use move to re-order")
    if not target.exists():
        if not args.create:
            raise RegisterError("no register at %s; repeat with --create to start it" % target)
        target.parent.mkdir(parents=True, exist_ok=True)
    with Lock([path, target]):
        items = load(path)
        chosen = select(args, items)
        if not chosen:
            print("nothing matched; nothing changed", file=sys.stderr)
            return 1
        destination = load(target) if target.exists() else []
        ident = next_id(destination)
        arrived = []
        for offset, item in enumerate(chosen):
            copy = {k: v for k, v in item.items() if k != "id"}
            copy["from"] = "%s#%d" % (path.name, item["id"])
            arrived.append(dict({"id": ident + offset}, **copy))
        destination.extend(arrived)
        save(target, destination)
        if args.command == "mv":
            gone = {item["id"] for item in chosen}
            save(path, [i for i in items if i["id"] not in gone], columns_of(items))
    verb = "moved" if args.command == "mv" else "copied"
    print("%s %d item(s) to %s as %s" % (verb, len(chosen), target, id_list(arrived)))
    return 0


def cmd_remove(args, path: Path) -> int:
    with Lock([path]):
        items = load(path)
        chosen = select(args, items)
        if not chosen:
            print("nothing matched; nothing changed", file=sys.stderr)
            return 1
        gone = {item["id"] for item in chosen}
        save(path, [i for i in items if i["id"] not in gone], columns_of(items))
    print("removed %s (%d item(s) left)" % (id_list(chosen), len(items) - len(chosen)))
    return 0


def cmd_render(args, path: Path) -> int:
    items = load(path)
    chosen = select(args, items, required=False)
    columns = pick_columns(args.cols, columns_of(items))
    if args.format == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(columns)
        for item in chosen:
            writer.writerow([text_of(item.get(c, "")) for c in columns])
        sys.stdout.write(buffer.getvalue())
        return 0

    def md(value) -> str:
        return text_of(value).replace("|", "\\|").replace("\r", "").replace("\n", "<br>")
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|" * len(columns))
    for item in chosen:
        print("| " + " | ".join(md(item.get(c, "")) for c in columns) + " |")
    return 0


def cmd_check(args, path: Path) -> int:
    data = load_raw(path)
    found = problems_in(data)
    if not found:
        print("ok: %d item(s), columns: %s" % (len(data), ", ".join(columns_of(data))))
        return 0
    if not args.repair:
        for line in found:
            print(line)
        print("%d problem(s). Mend with: register.py %s check --repair" % (len(found), path),
              file=sys.stderr)
        return 1
    if not isinstance(data, list):
        raise RegisterError("the file is not a JSON array, so there is nothing to repair; "
                            "restore it, or start again with init")
    with Lock([path]):
        items = [i if isinstance(i, dict) else {"title": text_of(i)} for i in data]
        seen: set[int] = set()
        for item in items:  # keep every sound id, so references to it still hold
            ident = item.get("id")
            if type(ident) is int and ident not in seen:
                seen.add(ident)
            else:
                item["id"] = None
        ident = max(seen, default=0)
        for item in items:
            if item["id"] is None:
                ident += 1
                item["id"] = ident
        save(path, items)
    print("repaired %d problem(s); %d item(s), columns: %s"
          % (len(found), len(items), ", ".join(columns_of(items))))
    return 0


# ---------------------------------------------------------------- command line

EXAMPLES = {
    "init": "init",
    "add": "add title=\"Fix login\" status=open",
    "get": "get 3,5-8",
    "set": "set 7 status=done note=\"merged\"",
    "col": "col add blocked_by --default none",
    "list": "list --where status=open --cols title,status",
    "count": "count --where status=open",
    "next": "next --where status=open --set status=running",
    "batch": "batch \"move 3 --first\" \"remove 5\" \"add title='New item' status=open\"",
    "find": "find refund policy",
    "move": "move 7 --before 3",
    "sort": "sort --by priority",
    "cp": "cp 3,5 --dest other.json",
    "mv": "mv --where status=done --dest done.json --create",
    "remove": "remove 7",
    "render": "render --format md --cols title,status",
    "check": "check --repair",
}


class Parser(argparse.ArgumentParser):
    """Report a malformed command line with the right form and a working example."""

    example = ""

    def error(self, message):
        lines = ["register: %s" % message]
        if self.example:
            lines.append("form:    %s" % " ".join(self.format_usage().split()[1:]))
            lines.append("example: register.py FILE %s" % self.example)
        else:
            lines.append("form:    register.py FILE COMMAND [arguments]   (the file comes first)")
            lines.append("commands: %s" % ", ".join(EXAMPLES))
        lines.append("Nothing was changed.")
        raise UsageError("\n".join(lines))


def positive(text: str) -> int:
    """An argparse type for counts and positions, which start at 1."""
    try:
        number = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError("%r is not a whole number" % text)
    if number < 1:
        raise argparse.ArgumentTypeError("%r must be 1 or more" % text)
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = Parser(
        prog="register.py", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", metavar="FILE", help="the register's JSON file")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    commands.required = True

    def command(name, handler, summary):
        sub = commands.add_parser(name, help=summary, description=summary,
                                  epilog="example: register.py FILE %s" % EXAMPLES[name])
        sub.example = EXAMPLES[name]
        sub.set_defaults(handler=handler)
        return sub

    def selectable(sub, positional=True):
        if positional:
            sub.add_argument("ids", nargs="*", help="ids: 3, 1,4-6, or all")
        sub.add_argument("--where", action="append", metavar="COND",
                         help="key=value, key!=value or key~part; repeat to narrow")

    def placeable(sub, with_last=False):
        sub.add_argument("--first", action="store_true", help="put at the start")
        if with_last:
            sub.add_argument("--last", action="store_true", help="put at the end")
        sub.add_argument("--to", type=positive, metavar="N", help="put at position N, counted from 1")
        sub.add_argument("--before", type=int, metavar="ID", help="put before this item")
        sub.add_argument("--after", type=int, metavar="ID", help="put after this item")

    command("init", cmd_init, "Create an empty register.")

    sub = command("add", cmd_add, "Add one item from key=value pairs, or many with --json.")
    sub.add_argument("pairs", nargs="*", metavar="key=value",
                     help="key=text, or key:=json for a number, boolean or list")
    sub.add_argument("--json", action="store_true",
                     help="read one object or an array of objects from standard input")
    sub.add_argument("--new-columns", action="store_true",
                     help="allow keys the register does not have yet; every item gets them")
    placeable(sub)

    sub = command("get", cmd_get, "Print the named items in full, as JSON.")
    selectable(sub)

    sub = command("set", cmd_set, "Set values on the named items.")
    sub.add_argument("targets", nargs="+", metavar="ids key=value",
                     help="ids (3, 1,4-6, all) and the values to set")
    selectable(sub, positional=False)

    sub = command("col", cmd_col, "Add, rename, drop or list columns.")
    sub.add_argument("action", choices=["add", "rename", "drop", "list"])
    sub.add_argument("names", nargs="*", help="column name(s); for rename: OLD NEW")
    sub.add_argument("--default", help="value every existing item gets (text)")
    sub.add_argument("--default-json", help="the same, as JSON: 0, false, []")

    sub = command("list", cmd_list, "Show items one per line, long values shortened.")
    selectable(sub)
    sub.add_argument("--cols", help="comma-separated columns to show")
    sub.add_argument("--limit", type=positive, metavar="N", help="show at most N items")
    sub.add_argument("--full", action="store_true", help="do not shorten long values")
    sub.add_argument("--json", action="store_true", help="print the items as JSON")

    sub = command("count", cmd_count, "Count items, optionally matching --where, grouped with --by.")
    selectable(sub)
    sub.add_argument("--by", metavar="COLUMN", help="one count per value of this column")

    sub = command("next", cmd_next, "Print the first matching item; exit 1 when none is left.")
    selectable(sub)
    sub.add_argument("--set", nargs="+", metavar="key=value",
                     help="also set these values on that item, in the same step: the way to "
                          "take an item when several agents share the register")

    sub = command("batch", cmd_batch,
                  "Run several actions in order as one uninterrupted step; all are applied or none.")
    sub.add_argument("actions", nargs="*", metavar="ACTION",
                     help="each action as one quoted argument, written like a command without "
                          "the file; with none given, one action per line of standard input")

    sub = command("find", cmd_find,
                  "Search by keywords when the id is not known; partial words and typos still match.")
    sub.add_argument("keywords", nargs="+", help="one or more words to look for, in any column")
    sub.add_argument("--where", action="append", metavar="COND",
                     help="search only items matching key=value, key!=value or key~part")
    sub.add_argument("--all", action="store_true", help="keep only items that hold every keyword")
    sub.add_argument("--cols", help="comma-separated columns to search (default: all)")
    sub.add_argument("--limit", type=positive, default=10, metavar="N", help="show the best N (default 10)")
    sub.add_argument("--full", action="store_true", help="do not shorten long values")
    sub.add_argument("--json", action="store_true", help="print the items as JSON")

    sub = command("move", cmd_move, "Re-order: put the named items somewhere else.")
    selectable(sub)
    placeable(sub, with_last=True)

    sub = command("sort", cmd_sort, "Re-order the whole register by one column.")
    sub.add_argument("--by", required=True, metavar="COLUMN")
    sub.add_argument("--desc", action="store_true", help="largest first")

    for name, summary in (("cp", "Copy the named items to the end of another register."),
                          ("mv", "Move the named items to the end of another register.")):
        sub = command(name, cmd_transfer, summary)
        selectable(sub)
        sub.add_argument("--dest", required=True, metavar="FILE", help="the other register")
        sub.add_argument("--create", action="store_true", help="start that register if it is missing")

    sub = command("remove", cmd_remove, "Delete the named items for good.")
    selectable(sub)

    sub = command("render", cmd_render, "Print the register as a Markdown table or CSV.")
    selectable(sub)
    sub.add_argument("--format", choices=["md", "csv"], default="md")
    sub.add_argument("--cols", help="comma-separated columns to show")

    sub = command("check", cmd_check, "Verify the file: an array of objects, unique ids, same keys.")
    sub.add_argument("--repair", action="store_true",
                     help="give ids to entries without a sound one and fill in missing keys")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        args = build_parser().parse_args(argv)
        return args.handler(args, Path(args.file).expanduser())
    except UsageError as err:
        print(err, file=sys.stderr)
        return 2
    except BatchError as err:
        print("register: %s" % err, file=sys.stderr)
        return err.status
    except RegisterError as err:
        print("register: %s" % err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
