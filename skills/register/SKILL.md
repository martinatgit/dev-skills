---
name: register
description: >-
  Manage a list of items reliably in a plain JSON file (an array of objects)
  through one small script: add items, fetch one by id, find items by
  keyword when the id is not known, set status or any other field on one or
  many items, add a column to every item, count what is left, take the next
  open item, re-order or sort, and copy or move items between lists. Use
  whenever you have to keep track of a list while you work: a backlog, a
  checklist, findings, files to migrate, test failures, review comments,
  candidates to triage, or any "go through all of these" job, even if
  phrased casually like "keep a list of", "track these", "how many are
  left", "which one was that" or "mark that one done". Prefer this over a
  hand-maintained Markdown list or table, and over editing a JSON file by
  hand. Do not use for the project's lasting TODO notes (use `update-todos`),
  for a glossary (use `terminology`), or for data an application reads at
  runtime.
---

# Register

A register is a list of items you keep track of while you work. It lives in one JSON file as an array of objects, and you change it only through `scripts/register.py`. The script keeps the file well-formed, gives every item a stable id, tells you what it did, and answers questions such as "what is next" and "how many are left" without you reading the whole file.

## The file

```json
[
  {"id": 1, "title": "Migrate billing export", "status": "open", "blocked_by": ""},
  {"id": 2, "title": "Update refund policy", "status": "done", "blocked_by": ""}
]
```

- **Order** is the array order.
- **Columns** are the keys. Every object has the same keys; adding a column adds the key to every object.
- **`id`** is a whole number the script assigns. It never changes when an item is edited, moved or sorted, so it is the way to refer to an item. You cannot set it.
- Nothing else is stored: no schema, no hidden state. The file path is given on every command.

## Three rules

1. **Write only through the script.** A hand edit is how ids collide and keys go missing. Every change has a command.
2. **Reading the file is allowed.** It is plain JSON: you may open it, or search it with your host's search tools, to look for an item or to see the whole picture. For a targeted question the commands are cheaper: `find`, `get`, `next`, `count` and `list` return only what you ask for.
3. **Run `check` when someone else may have touched the file**, and before you rely on a register you did not create.

## Commands

`<skill-dir>` is the folder holding this file. Every command has the form:

```sh
python3 "<skill-dir>/scripts/register.py" <file> <command> [arguments]
```

Below, `reg` stands for `python3 "<skill-dir>/scripts/register.py" <file>`. The file always comes first.

| To | Run |
|---|---|
| Start a register | `reg init` |
| Add an item | `reg add title="Fix login" status=open` |
| Add many items | `reg add --json` with an array of objects on standard input |
| Fetch items in full | `reg get 7` · `reg get 3,5-8` |
| Find items when you do not know the id | `reg find refund` · `reg find refund policy --all` |
| Take the next item to work on | `reg next --where status=open` · shared register: `reg next --where status=open --set status=running` |
| Do several things as one step | `reg batch "move 3 --first" "remove 5" "add title='New item' status=open"` |
| Count what is left | `reg count --where status=open` · `reg count --by status` |
| Look at the list | `reg list` · `reg list --where status!=done --cols title,status --limit 20` |
| Update items | `reg set 7 status=done note="merged"` · `reg set --where status=open status=held` |
| Add a column to every item | `reg col add blocked_by` · `reg col add priority --default low` |
| Rename, drop or list columns | `reg col rename note comment` · `reg col drop priority` · `reg col list` |
| Shift an item | `reg move 7 --first` · `--last` · `--to 3` · `--before 4` · `--after 4` |
| Sort the list | `reg sort --by priority` · `reg sort --by date --desc` |
| Copy or move to another register | `reg cp 3,5 --dest done.json` · `reg mv --where status=done --dest done.json --create` |
| Delete items for good | `reg remove 7` |
| Show it to a person | `reg render` (Markdown table) · `reg render --format csv` |
| Verify or mend the file | `reg check` · `reg check --repair` |

**Naming items.** Wherever a command acts on items, name them by id (`7`, `3,5-8`, `all`) or by `--where`. A condition is `key=value`, `key!=value` or `key~part` (contains, ignoring case); `key=` matches an empty value. Repeat `--where` to narrow: all conditions must hold.

**Values.** `key=text` stores a string. For a number, a boolean or a list write `key:=3`, `key:=true`, `key:=["a","b"]`. Put quotes around a value that holds spaces: `note="two words"`.

**Columns.** A column name is one word (`blocked_by`, not `blocked by`). `set` and `add` refuse a key that is not a column, so a typo such as `staus=done` cannot create a stray field: add the column first with `col add`, or pass `--new-columns` to `add`. The first item of an empty register defines its columns.

## Finding an item without its id

`reg find <keyword>...` searches every column and prints the matching items, best first, each with its id.

- A keyword matches as a whole word, as part of a word (`migr` finds "Migrate"), or as a near spelling (`refnud` finds "refund"); case is ignored.
- With several keywords, items that hold more of them come first. `--all` keeps only items that hold every keyword.
- `--cols title,note` searches those columns only; `--where status=open` searches only matching items; `--limit N` shows the best N (default 10).
- For an exact condition on one column use `list --where`; for a pattern the commands cannot express, read or search the JSON file directly.

## Several agents, one register

Any number of agents may run commands on the same register at the same time. The script takes an exclusive lock for every change, so commands run one after another, never interleaved: no update is lost and the file is never half-written. A command that finds the register busy waits for its turn (up to 30 seconds) and then proceeds; you do nothing special. The lock belongs to the running command, so a command that crashes cannot leave the register locked. While a command runs you may see `<file>.lock` beside the register; it is not data, and it disappears.

The lock covers one command. Two things need more than that:

- **Taking an item.** With plain `next`, two agents asking at the same moment both get item 1 and both work on it. Use `reg next --where status=open --set status=running owner=<your name>`: it finds the item and marks it in one locked step, so every agent receives a different item. It prints the item as it is after the change.
- **Steps that belong together.** When several changes must happen with nothing in between, submit them as a batch.

## Batch: several actions as one step

```sh
reg batch "move 3 --first" "remove 5" "add title='New item' status=open"
```

- Each action is one quoted argument, written exactly like a command without the file. Inside it, quote values that hold spaces with single quotes. With no action arguments, the batch is read from standard input, one action per line; blank lines and lines starting with `#` are skipped.
- The actions run **in order**, and a later action sees what an earlier one did (`col add owner`, then `set 1 owner=ops`).
- The batch holds the lock from first to last action: **no other command runs in between**.
- **All or none.** If any action is malformed, fails or matches nothing, the batch is abandoned and the register is left exactly as it was. The message names the action and the reason; correct it and submit the whole batch again.
- Any command may be an action except `init`, `cp`, `mv`, `check`, `add --json` and `batch` itself. Reading commands (`count`, `get`, `list`) are allowed, to see the state between or after the changes.

## What comes back

Every command prints its result on standard output. Use these lines to learn ids and to confirm that the change happened; you do not need to read the file afterwards.

| Command | Prints |
|---|---|
| `init` | `created <file>; the first item you add defines the columns` |
| `add` | `added 4 (4 item(s) in the register)`: the new item's id. For several items the ids in input order: `added 4,5,6 (...)` |
| `get` | One item: the JSON object with all its keys. Several: a JSON array of objects |
| `find` | A header line of column names, then one line per match, best first, as `id \| value \| value`; then `2 of 40 item(s) found, best first; 1 with every keyword` |
| `next` | The first matching item as a JSON object, and `3 left, this one included` on standard error. When nothing matches: `none left`, exit status 1 |
| `next --set` | The item it took, as a JSON object with the new values already in it, and `taken: set status on item 4; 11 more matched` on standard error. When nothing matches: `none left`, exit status 1 |
| `batch` | One numbered result per action, in order: `1: moved 3 to position 1`, `2: removed 5 (11 item(s) left)`, `3: added 13 (12 item(s) in the register)`; a result of several lines follows its number on the next line. Then `batch done: 3 action(s) applied`. When an action fails: no results, and on standard error `register: action 2 of 3 (remove 9) failed: no item with id 9` followed by the statement that nothing was changed |
| `count` | `3 of 40 item(s)`. With `--by status`, first one line per value: `open: 3` |
| `list` | A header line of column names, one line per item as `id \| value \| value`, then `3 of 40 item(s)` |
| `set` | `set status, note on 2 item(s): 1,3`: the columns set and the ids changed |
| `col add` / `rename` / `drop` | `added column blocked_by to 40 item(s)` · `renamed column note to comment` · `dropped column priority from 40 item(s)` |
| `col list` | The column names in order: `id, title, status, blocked_by` |
| `move` | `moved 7 to position 1` |
| `sort` | `sorted 40 item(s) by priority` |
| `cp` / `mv` | `moved 3 item(s) to done.json as 1,2,3`: the ids the items have in the other register |
| `remove` | `removed 7 (39 item(s) left)` |
| `render` | The Markdown table or the CSV text, nothing else |
| `check` | `ok: 40 item(s), columns: id, title, status`, or one line per problem with exit status 1 |

`list` and `find` shorten long values to keep lines readable: add `--full` for the whole value, or `--json` for exact data as a JSON array.

**Exit status.** 0: done. 1: nothing matched, none left, or `check` found problems; nothing was changed. 2: the request could not be carried out; nothing was changed. A failed batch has the status of the action that failed.

**When a request is malformed** the script exits with status 2 and explains on standard error what was wrong and how to write it, so that you can correct the command and run it again:

```text
register: 'today' is not an id. Name items by id (3), several ids (1,4), a range (5-8) or 'all', or select them with --where key=value. To find an id from a keyword use: find <keyword>. If 'today' is part of a value, put the whole value in quotes: key="two words"
```

```text
register: the following arguments are required: --by
form:    register.py FILE sort [-h] --by COLUMN [--desc]
example: register.py FILE sort --by priority
Nothing was changed.
```

Read the message, fix that one thing, and repeat the command. `reg <command> --help` shows a command's arguments and an example.

## Working through a list

The usual loop, for any "do all of these" job:

1. `reg init`, then add the items, each with a `status` of `open`.
2. `reg next --where status=open` gives the item to work on, with its id. When other agents work through the same register, take it instead: `reg next --where status=open --set status=running`.
3. Do the work, then record the outcome on that id: `reg set <id> status=done` or `status=failed error="..."`.
4. Repeat from step 2 until `next` says `none left`.
5. `reg count --by status` gives the summary to report.

When an item needs information the register does not hold yet (who blocks it, what was tried, when it was checked), add a column and fill it in on the items concerned.

## Conventions worth keeping

- **A `status` column** with a small fixed vocabulary, chosen at the start: for example `open`, `running`, `done`, `failed`, `skipped`. `count --by status` then shows any misspelt value at a glance.
- **Mark, do not delete.** Prefer `status=dropped` with a reason to `remove`: a removed item's id can be given out again later, the reason is lost, and a register emptied of all items forgets its columns.
- **One register per kind of item.** Move finished or rejected items to a second register with `mv` when the working list should stay short; each moved item records its origin in a `from` column.
- **Several agents, one register.** Each agent takes its items with `next --set` and changes only the items it took. An `owner` column makes it visible who holds what.

## Examples

**Typical: a migration checklist.** Forty files must move to a new API.

```sh
reg init
reg add --json < files.json                # added 1,2,3,...,40 (40 item(s) in the register)
reg next --where status=open               # {"id": 1, "title": "src/a.py", "status": "open"}
reg set 1 status=done                      # set status on 1 item(s): 1
reg col add error                          # added column error to 40 item(s)
reg set 2 status=failed error="imports a removed module"
reg find billing export                    # which item was the billing export? prints it with its id
reg count --by status                      # done: 1 / failed: 1 / open: 38 / 40 of 40 item(s)
```

**Edge: someone edited the file by hand.** `reg list` stops with "damaged (entry 3 repeats id 2)". Run `reg check` to see every problem, then `reg check --repair`: entries without a sound id get a new one, sound ids are kept so that existing references still hold, missing keys are filled with an empty value, and a bare string becomes an item with that string as its `title`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "no register at ..." | The path is wrong, or the register was never started: `reg init`. |
| "invalid choice" naming one of your values | The file path is missing: it comes before the command. |
| "no column ..." | A typo, or a new column: `reg col list` shows the columns; `reg col add <name>` adds one. |
| "... is not an id" | A value with spaces was not quoted, or you meant a keyword: quote the value, or use `find`. |
| "... stayed in use by another register command" | Other commands held the register for 30 seconds. Nothing was changed: run the command again. |
| "action N of M (...) failed" | One action of a batch could not run, so none was applied. Fix that action and submit the whole batch again. |
| "... is not valid JSON" | The file was damaged outside the script. Restore it from version control or a backup; `check --repair` cannot mend broken syntax. |
| `python3` is not found | Use the interpreter name your system has (`python` or `py -3`). |
