"""The register skill's script: a JSON array of objects managed through commands."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "skills" / "register" / "scripts" / "register.py"


class RegisterTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "items.json"

    def run_cmd(self, *args, file=None, stdin=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(file or self.file), *args],
            input=stdin, capture_output=True, text=True, encoding="utf-8", check=False)

    def ok(self, *args, **kwargs):
        out = self.run_cmd(*args, **kwargs)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        return out

    def items(self, file=None):
        return json.loads((file or self.file).read_text(encoding="utf-8"))

    def seed(self):
        self.ok("init")
        self.ok("add", "title=Alpha", "status=open")
        self.ok("add", "title=Beta", "status=done")
        self.ok("add", "title=Gamma", "status=open")

    def order(self, file=None):
        return [item["id"] for item in self.items(file)]

    # ------------------------------------------------------------ basics

    def test_init_creates_an_empty_array_and_refuses_to_overwrite(self):
        self.ok("init")
        self.assertEqual(self.items(), [])
        again = self.run_cmd("init")
        self.assertEqual(again.returncode, 2)
        self.assertIn("already exists", again.stderr)

    def test_commands_on_a_missing_register_name_the_fix(self):
        out = self.run_cmd("add", "title=x")
        self.assertEqual(out.returncode, 2)
        self.assertIn("init", out.stderr)
        out = self.run_cmd("add", "title=x", file=self.root / "no-such-dir" / "r.json")
        self.assertEqual(out.returncode, 2)

    def test_add_assigns_ids_and_keeps_the_file_a_plain_array(self):
        self.seed()
        self.assertEqual(self.items(), [
            {"id": 1, "title": "Alpha", "status": "open"},
            {"id": 2, "title": "Beta", "status": "done"},
            {"id": 3, "title": "Gamma", "status": "open"},
        ])

    def test_add_gives_a_new_item_every_existing_column(self):
        self.seed()
        self.ok("add", "title=Delta")
        self.assertEqual(self.items()[-1], {"id": 4, "title": "Delta", "status": ""})

    def test_add_rejects_an_unknown_key_unless_asked(self):
        self.seed()
        out = self.run_cmd("add", "title=Delta", "staus=open")
        self.assertEqual(out.returncode, 2)
        self.assertIn("no column staus", out.stderr)
        self.assertEqual(len(self.items()), 3)
        self.ok("add", "title=Delta", "owner=ops", "--new-columns")
        self.assertTrue(all("owner" in item for item in self.items()))

    def test_add_many_from_json_and_at_a_position(self):
        self.seed()
        self.ok("add", "--json", "--after", "1",
                stdin='[{"title": "A2", "status": "open"}, {"title": "A3", "status": "open", "id": 99}]')
        self.assertEqual(self.order(), [1, 4, 5, 2, 3])

    def test_typed_values(self):
        self.ok("init")
        self.ok("add", "title=Alpha", "size:=3", "tags:=[\"a\"]", "note=a:=b")
        self.assertEqual(self.items()[0],
                         {"id": 1, "title": "Alpha", "size": 3, "tags": ["a"], "note": "a:=b"})

    # ------------------------------------------------------------ reading

    def test_get_one_and_several(self):
        self.seed()
        self.assertEqual(json.loads(self.ok("get", "2").stdout)["title"], "Beta")
        self.assertEqual(len(json.loads(self.ok("get", "1,3").stdout)), 2)
        missing = self.run_cmd("get", "9")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("no item with id 9", missing.stderr)

    def test_list_filters_and_shortens(self):
        self.seed()
        self.ok("set", "1", "title=" + "x" * 200)
        out = self.ok("list", "--where", "status=open", "--cols", "title").stdout.splitlines()
        self.assertEqual(out[0], "id | title")
        self.assertEqual(len(out), 4)
        self.assertLess(len(out[1]), 80)
        self.assertEqual(out[-1], "2 of 3 item(s)")

    def test_where_operators(self):
        self.seed()
        self.assertIn("1 of 3", self.ok("count", "--where", "status!=open").stdout)
        self.assertIn("1 of 3", self.ok("count", "--where", "title~amm").stdout)
        self.assertIn("1 of 3", self.ok("count", "--where", "status=open", "--where", "title~alp").stdout)
        bad = self.run_cmd("count", "--where", "stat=open")
        self.assertEqual(bad.returncode, 2)

    def test_count_by(self):
        self.seed()
        self.assertEqual(self.ok("count", "--by", "status").stdout.splitlines(),
                         ["open: 2", "done: 1", "3 of 3 item(s)"])

    def test_next_returns_the_first_match_then_reports_none_left(self):
        self.seed()
        self.assertEqual(json.loads(self.ok("next", "--where", "status=open").stdout)["id"], 1)
        self.ok("set", "all", "status=done")
        out = self.run_cmd("next", "--where", "status=open")
        self.assertEqual(out.returncode, 1)
        self.assertIn("none left", out.stdout)

    def seed_search(self):
        self.ok("init")
        self.ok("add", "title=Migrate billing export", "note=nightly job", "status=open")
        self.ok("add", "title=Update refund policy", "note=billing team asked", "status=done")
        self.ok("add", "title=Rotate signing keys", "note=", "status=open")

    def found(self, *args):
        out = self.ok("find", *args, "--json")
        return [item["id"] for item in json.loads(out.stdout)]

    def test_find_by_one_keyword_in_any_column(self):
        self.seed_search()
        self.assertEqual(self.found("billing"), [1, 2])
        self.assertEqual(self.found("billing", "--cols", "title"), [1])

    def test_find_ranks_items_holding_more_keywords_first(self):
        self.seed_search()
        self.assertEqual(self.found("refund", "billing"), [2, 1])
        self.assertEqual(self.found("refund", "billing", "--all"), [2])
        self.assertEqual(self.found("refund billing", "--all"), [2])

    def test_find_tolerates_partial_words_typos_and_case(self):
        self.seed_search()
        self.assertEqual(self.found("migr"), [1])
        self.assertEqual(self.found("Refnud"), [2])
        self.assertEqual(self.found("SIGNING"), [3])

    def test_find_within_a_filter_and_with_a_limit(self):
        self.seed_search()
        self.assertEqual(self.found("billing", "--where", "status=open"), [1])
        self.assertEqual(self.found("billing", "--limit", "1"), [1])
        out = self.ok("find", "billing").stdout.splitlines()
        self.assertEqual(out[0], "id | title | note | status")
        self.assertEqual(out[-1], "2 of 3 item(s) found, best first")

    def test_find_nothing_exits_one(self):
        self.seed_search()
        out = self.run_cmd("find", "kubernetes")
        self.assertEqual(out.returncode, 1)
        self.assertIn("nothing found", out.stdout)

    # ------------------------------------------------------------ changing

    def test_set_by_ids_by_where_and_rejects_unknown_column(self):
        self.seed()
        self.ok("set", "1,3", "status=held")
        self.assertEqual([i["status"] for i in self.items()], ["held", "done", "held"])
        self.ok("set", "--where", "status=held", "status=open")
        self.assertEqual([i["status"] for i in self.items()], ["open", "done", "open"])
        bad = self.run_cmd("set", "1", "staus=done")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("col add staus", bad.stderr)
        self.assertEqual(self.run_cmd("set", "1", "id=7").returncode, 2)
        self.assertEqual(self.run_cmd("set", "--where", "status=nope", "status=x").returncode, 1)

    def test_columns_add_rename_drop(self):
        self.seed()
        self.ok("col", "add", "blocked_by", "error", "--default", "none")
        self.assertTrue(all(i["blocked_by"] == "none" and i["error"] == "none" for i in self.items()))
        self.ok("col", "rename", "error", "last_error")
        self.assertEqual(self.ok("col", "list").stdout.strip(),
                         "id, title, status, blocked_by, last_error")
        self.ok("col", "drop", "blocked_by")
        self.assertTrue(all("blocked_by" not in i for i in self.items()))
        self.assertEqual(self.run_cmd("col", "drop", "id").returncode, 2)
        self.assertEqual(self.run_cmd("col", "add", "title").returncode, 2)

    def test_move_keeps_ids(self):
        self.seed()
        self.ok("move", "3", "--first")
        self.assertEqual(self.order(), [3, 1, 2])
        self.ok("move", "3", "--after", "2")
        self.assertEqual(self.order(), [1, 2, 3])
        self.ok("move", "1,2", "--last")
        self.assertEqual(self.order(), [3, 1, 2])
        self.ok("move", "2", "--to", "2")
        self.assertEqual(self.order(), [3, 2, 1])
        self.assertEqual(self.run_cmd("move", "2", "--before", "2").returncode, 2)
        self.assertEqual(self.run_cmd("move", "2").returncode, 2)

    def test_sort_text_numbers_and_empty_last(self):
        self.seed()
        self.ok("col", "add", "size")
        self.ok("set", "1", "size=10")
        self.ok("set", "3", "size=9")
        self.ok("sort", "--by", "size")
        self.assertEqual(self.order(), [3, 1, 2])
        self.ok("sort", "--by", "size", "--desc")
        self.assertEqual(self.order(), [1, 3, 2])
        self.ok("sort", "--by", "title")
        self.assertEqual(self.order(), [1, 2, 3])

    def test_copy_and_move_between_registers(self):
        self.seed()
        other = self.root / "done.json"
        missing = self.run_cmd("mv", "2", "--dest", str(other))
        self.assertEqual(missing.returncode, 2)
        self.ok("mv", "--where", "status=done", "--dest", str(other), "--create")
        self.assertEqual(self.order(), [1, 3])
        self.assertEqual(self.items(other),
                         [{"id": 1, "title": "Beta", "status": "done", "from": "items.json#2"}])
        self.ok("cp", "1", "--dest", str(other))
        self.assertEqual(self.order(), [1, 3])
        self.assertEqual(self.items(other)[1]["from"], "items.json#1")
        self.assertEqual(self.items(other)[1]["id"], 2)

    def test_remove(self):
        self.seed()
        self.ok("remove", "2")
        self.assertEqual(self.order(), [1, 3])

    def test_render_markdown_and_csv(self):
        self.seed()
        self.ok("set", "1", "title=a|b")
        md = self.ok("render", "--cols", "title").stdout.splitlines()
        self.assertEqual(md[0], "| id | title |")
        self.assertEqual(md[2], "| 1 | a\\|b |")
        csv_out = self.ok("render", "--format", "csv").stdout.splitlines()
        self.assertEqual(csv_out[0], "id,title,status")

    # ------------------------------------------------------------ malformed requests

    def refused(self, *args, expect, stdin=None):
        """A malformed request exits 2, explains itself, and changes nothing."""
        before = self.file.read_text(encoding="utf-8")
        out = self.run_cmd(*args, stdin=stdin)
        self.assertEqual(out.returncode, 2, out.stdout + out.stderr)
        self.assertTrue(out.stderr.startswith("register: "), out.stderr)
        for part in expect:
            self.assertIn(part, out.stderr)
        self.assertEqual(self.file.read_text(encoding="utf-8"), before)
        return out

    def test_malformed_values_and_selectors_say_what_to_write(self):
        self.seed()
        self.refused("add", "title", expect=["not a key=value pair"])
        self.refused("set", "1", "title=merged", "today", expect=["'today' is not an id", "quotes"])
        self.refused("get", "one", expect=["find <keyword>"])
        self.refused("get", "8-5", expect=["write it as 5-8"])
        self.refused("get", expect=["name the items"])
        self.refused("set", "1", "size:=big", expect=["must be JSON"])
        self.refused("list", "--where", "status", expect=["key=value, key!=value or key~part"])
        self.refused("col", "add", "blocked by", expect=["not a usable column name"])
        self.refused("add", "bad,name=x", "--new-columns", expect=["not a usable column name"])

    def test_malformed_command_line_shows_the_form_and_an_example(self):
        self.seed()
        self.refused("list", "--limit", "0", expect=["must be 1 or more", "form:", "example:"])
        self.refused("move", "1", "--to", "x", expect=["not a whole number", "example:"])
        self.refused("sort", expect=["--by", "example: register.py FILE sort --by priority"])
        self.refused("frobnicate", expect=["invalid choice", "commands:", "Nothing was changed."])

    def test_forgetting_the_file_argument_is_explained(self):
        out = subprocess.run([sys.executable, "-B", str(SCRIPT), "add", "title=x"],
                             capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(out.returncode, 2)
        self.assertIn("the file comes first", out.stderr)

    # ------------------------------------------------------------ integrity

    def test_check_reports_and_repairs_a_hand_edit(self):
        self.file.write_text(json.dumps([
            {"id": 1, "title": "Alpha", "status": "open"},
            {"id": 1, "title": "Beta"},
            {"title": "Gamma", "status": "open"},
            "Delta",
        ]), encoding="utf-8")
        out = self.run_cmd("check")
        self.assertEqual(out.returncode, 1)
        self.assertIn("repeats id 1", out.stdout)
        refused = self.run_cmd("list")
        self.assertEqual(refused.returncode, 2)
        self.assertIn("check --repair", refused.stderr)
        self.ok("check", "--repair")
        items = self.items()
        self.assertEqual([i["id"] for i in items], [1, 2, 3, 4])
        self.assertEqual(items[3]["title"], "Delta")
        self.assertTrue(all(set(i) == {"id", "title", "status"} for i in items))
        self.assertIn("ok:", self.ok("check").stdout)

    def test_invalid_json_is_refused_and_left_alone(self):
        self.file.write_text("[{", encoding="utf-8")
        out = self.run_cmd("add", "title=x")
        self.assertEqual(out.returncode, 2)
        self.assertEqual(self.file.read_text(encoding="utf-8"), "[{")

    def test_no_lock_or_temporary_file_is_left_behind(self):
        self.seed()
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["items.json"])

    # ------------------------------------------------------------ several agents at once

    def load_script(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("register_script", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def start(self, *args):
        return subprocess.Popen(
            [sys.executable, "-B", str(SCRIPT), str(self.file), *args],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")

    def test_a_held_lock_blocks_writers_but_not_readers(self):
        self.seed()
        module = self.load_script()
        module.LOCK_WAIT_SECONDS = 0.3
        with module.Lock([self.file]):
            self.ok("count")
            self.assertEqual(module.main([str(self.file), "add", "title=x"]), 2)
        self.assertEqual(len(self.items()), 3)
        self.assertEqual(module.main([str(self.file), "add", "title=x"]), 0)
        self.assertEqual(len(self.items()), 4)

    def test_a_lock_file_left_by_a_dead_process_does_not_block(self):
        self.seed()
        (self.root / "items.json.lock").write_text("", encoding="utf-8")
        self.ok("add", "title=Delta")
        self.assertEqual(len(self.items()), 4)

    def test_parallel_writers_lose_no_update(self):
        self.ok("init")
        self.ok("add", "title=seed", "status=open")
        runs = [self.start("add", "title=item %d" % n, "status=open") for n in range(24)]
        for run in runs:
            out, err = run.communicate(timeout=120)
            self.assertEqual(run.returncode, 0, out + err)
        items = self.items()
        self.assertEqual(sorted(i["id"] for i in items), list(range(1, 26)))
        self.assertEqual(len({i["title"] for i in items}), 25)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["items.json"])
        self.assertIn("ok:", self.ok("check").stdout)

    def test_parallel_takers_never_get_the_same_item(self):
        self.ok("init")
        for n in range(8):
            self.ok("add", "title=item %d" % n, "status=open", "owner=")
        runs = [self.start("next", "--where", "status=open", "--set", "status=taken", "owner=agent")
                for _ in range(14)]
        taken, none_left = [], 0
        for run in runs:
            out, err = run.communicate(timeout=120)
            if run.returncode == 0:
                taken.append(json.loads(out)["id"])
            else:
                self.assertEqual(run.returncode, 1, out + err)
                none_left += 1
        self.assertEqual(sorted(taken), list(range(1, 9)))
        self.assertEqual(none_left, 6)
        self.assertTrue(all(i["status"] == "taken" for i in self.items()))

    def test_next_with_set_returns_the_item_as_changed(self):
        self.seed()
        item = json.loads(self.ok("next", "--where", "status=open", "--set", "status=running").stdout)
        self.assertEqual(item, {"id": 1, "title": "Alpha", "status": "running"})
        self.assertEqual(self.run_cmd("next", "--where", "status=open", "--set", "staus=x").returncode, 2)

    # ------------------------------------------------------------ batch

    def test_batch_applies_actions_in_order_and_reports_each(self):
        self.seed()
        out = self.ok("batch", "move 3 --first", "remove 2", "add title='New item' status=open",
                      "set --where title~new status=held", "count --by status")
        self.assertEqual(self.items(), [
            {"id": 3, "title": "Gamma", "status": "open"},
            {"id": 1, "title": "Alpha", "status": "open"},
            {"id": 4, "title": "New item", "status": "held"},
        ])
        lines = out.stdout.splitlines()
        self.assertEqual(lines[0], "1: moved 3 to position 1")
        self.assertEqual(lines[1], "2: removed 2 (2 item(s) left)")
        self.assertEqual(lines[2], "3: added 4 (3 item(s) in the register)")
        self.assertEqual(lines[3], "4: set status on 1 item(s): 4")
        self.assertEqual(lines[4], "5:")
        self.assertEqual(lines[-1], "batch done: 5 action(s) applied")

    def test_batch_is_all_or_nothing(self):
        self.seed()
        before = self.file.read_text(encoding="utf-8")
        out = self.run_cmd("batch", "remove 2", "set 9 status=done", "add title=Delta")
        self.assertEqual(out.returncode, 2)
        self.assertIn("action 2 of 3 (set 9 status=done) failed: no item with id 9", out.stderr)
        self.assertIn("none of its actions was applied", out.stderr)
        self.assertEqual(out.stdout, "")
        self.assertEqual(self.file.read_text(encoding="utf-8"), before)
        nothing = self.run_cmd("batch", "remove 2", "set --where status=nope status=x")
        self.assertEqual(nothing.returncode, 1)
        self.assertEqual(self.file.read_text(encoding="utf-8"), before)

    def test_batch_later_actions_see_earlier_ones(self):
        self.seed()
        self.ok("batch", "col add owner", "set 1 owner=ops", "add title=Delta owner=dev")
        self.assertEqual([i["owner"] for i in self.items()], ["ops", "", "", "dev"])

    def test_batch_from_standard_input_and_read_only(self):
        self.seed()
        before = self.file.read_text(encoding="utf-8")
        out = self.ok("batch", stdin="# two questions\ncount --where status=open\n\nget 2\n")
        self.assertIn("1: 2 of 3 item(s)", out.stdout)
        self.assertIn("the register was not changed", out.stdout)
        self.assertEqual(self.file.read_text(encoding="utf-8"), before)

    def test_batch_refuses_malformed_and_unsuitable_actions_before_changing_anything(self):
        self.seed()
        self.refused("batch", "remove 2", "sort", expect=["action 2 of 2 (sort) failed", "--by"])
        self.refused("batch", "remove 2", "mv 1 --dest other.json",
                     expect=["'mv' cannot be part of a batch"])
        self.refused("batch", "add title='unclosed", expect=["cannot be read", "quote"])
        self.refused("batch", stdin="\n", expect=["the batch is empty"])

    # ------------------------------------------------------------ standard input encoding

    def run_bytes(self, *args, data: bytes):
        """Pipe raw bytes in while the interpreter's own choice for stdin is cp1252 (Windows)."""
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        env.pop("PYTHONUTF8", None)
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(self.file), *args],
            input=data, capture_output=True, env=env, check=False)

    def test_add_json_reads_standard_input_as_utf8(self):
        title = "Grüße – café 日本語 Łódź \U0001F600"
        self.ok("init")
        data = json.dumps([{"title": title}], ensure_ascii=False).encode("utf-8")
        out = self.run_bytes("add", "--json", data=data)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(self.items()[0]["title"], title)

    def test_batch_reads_standard_input_as_utf8(self):
        title = "Müller 日本 Łódź"
        self.ok("init")
        out = self.run_bytes("batch", data=('add title="%s"\n' % title).encode("utf-8"))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(self.items()[0]["title"], title)

    def test_standard_input_may_start_with_a_byte_order_mark(self):
        self.ok("init")
        out = self.run_bytes("add", "--json", data=b'\xef\xbb\xbf[{"title": "caf\xc3\xa9"}]')
        self.assertEqual(out.returncode, 0, out.stderr)
        out = self.run_bytes("batch", data=b"\xef\xbb\xbfset 1 title=th\xc3\xa9\n")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(self.items()[0]["title"], "thé")

    def test_standard_input_that_is_not_utf8_is_refused(self):
        self.ok("init")
        before = self.file.read_bytes()
        for args in (("add", "--json"), ("batch",)):
            out = self.run_bytes(*args, data=b'[{"title": "caf\xe9"}]')  # Latin-1, not UTF-8
            self.assertEqual(out.returncode, 2, out.stderr)
            self.assertIn(b"UTF-8", out.stderr)
            self.assertNotIn(b"Traceback", out.stderr)
            self.assertEqual(self.file.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
