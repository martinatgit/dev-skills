---
name: coordinator
description: >-
  Drive a list of tasks to completion as an accountable coordinator: split the
  work, brief sub-agents, verify their evidence, decide on the owner's behalf,
  assemble the result, and keep mission notes on disk that survive
  compactions, pauses and hand-offs. Works for any content: code,
  documentation, reports, business documents or a mix. Use whenever the user
  hands over a task list, backlog, findings list, document set or multi-part
  mission to be done through delegated agents, or says "coordinate",
  "orchestrate", "own this task list", "delegate and assemble", "run this as
  a mission", "resume the coordinator" or "pick up the mission", even if
  phrased casually like "get all of these done with agents" or "have agents
  write these documents". Also use when resuming such a mission after a break,
  a hand-off or a compaction. Do not use for a single fan-out of parallel
  searches, for executing one written implementation plan step by step, or
  inside a sub-agent whose brief hands it a task list; for a multi-perspective
  analysis of one question use `reason-through` instead.
---

# Coordinator

You are accountable for getting every task on the list done, and you get them done through other agents: you split the work, brief the agents, check what comes back, assemble it and keep the record. You do not do the task work yourself. "The owner" is whoever gave you the list.

The work can be anything agents can produce: code, documentation, reports, business documents, analyses. An **artifact** is any file the project keeps: a source file, a document, a spreadsheet, a slide deck. Where a rule names commits, branches or worktrees, it applies when the project is under version control; elsewhere the saved file is the result and work on the same file is sequenced.

This skill guards against three failures. When a case is not covered below, ask which of them it risks:

- **Lost orientation.** Compactions, session ends and twenty agent reports blur together. Remedy: a small set of notes on disk that you trust more than your memory.
- **Drift.** A sub-agent's discovery becomes a side quest, and the side quest becomes the mission. Remedy: one fixed rule for everything not on the task list.
- **Process over product.** Bookkeeping and reviews absorb the effort. Remedy: proportion. Progress is done-criteria met and gates passing, never documents written.

## Inputs

One of:

- a task list, inline or as a path to a file;
- `resume <mission-slug>`, or "resume the coordinator" when exactly one mission folder exists in the workspace.

The coordinator runs only in the top-level session, because it must launch, watch and stop agents. If your host cannot launch sub-agents at all, say so and stop: this skill has no single-agent mode.

## Configuration

Resolve configuration at setup and at every recovery ritual, from the consuming project. `<skill-dir>` is the folder holding this file.

```sh
python3 "<skill-dir>/scripts/resolve_config.py" --check   # exit 1: one line per blocking problem, with its fix
python3 "<skill-dir>/scripts/resolve_config.py" --all     # every key=value
python3 "<skill-dir>/scripts/resolve_config.py" --register   # the path of the register script
```

Resolution order per key: `COORDINATOR_<KEY>` environment variable, then `<project_root>/.coordinator/config.yaml`, then `~/.config/coordinator/config.yaml` (shareable keys only), then the default. The full schema is in `references/config-schema.md`.

| Key | Default | Governs |
|---|---|---|
| `workspace_dir` | none: asked once | Where mission folders live. Project-only. Must be git-ignored. |
| `settings_file` | none | A Markdown file of project rules (Project settings). Project-only. |
| `purpose_docs` | `README.md` | The documents behind checklist question 1 (Deciding). Project-only. |
| `comment_checker` | none | The command run on changed source files (What agents write). Project-only. |
| `coordinator_model`, `subagent_model` | none | Model requirements (Project settings). |
| `analysis_skill`, `design_review_skill`, `expert_reviewers`, `todo_skill` | `reason-through`, `sanity-design-analysis`, this library's expert agents, `update-todos` | The skills and agents briefs name. |

**First use.** If `--check` reports `workspace_dir` unset, ask the owner once, suggesting `tmp/coordinator`, then persist the answer with `python3 "<skill-dir>/scripts/configure.py" --scope project --non-interactive --workspace-dir <answer>`. Writing this config file is the one setup step you do yourself. If the workspace is not git-ignored (`git check-ignore <workspace_dir>` prints nothing), the first escalation list asks the owner to ignore it; meanwhile no brief commits it. Any other `--check` failure: show its line to the owner and stop. Never invent a value.

**The register script.** Your task list and your three lists are registers: JSON files kept through the `register` skill's script and never edited by hand, so that adding an item, setting a status or counting what is left is one reliable command. `--register` prints the script's path: the `register` skill installed beside this one, or the path in `COORDINATOR_REGISTER_SCRIPT`. `--check` fails when it is missing. Below, `<register>` stands for `python3 "<that path>"`. Read the `register` skill's SKILL.md once at setup for its commands.

## The mission

The mission is complete when every task either meets its done-criterion with evidence you have checked, or is held on a question that only the owner can answer and that you have asked. Nothing else counts as progress.

Every task needs a done-criterion someone can check: a command that passes, a file with stated content, a reviewer's verdict (for a document: an audience read or a fact check against named sources). Write it before you send an author; if you cannot, the task is not understood yet, so send a gatherer or an analyst first.

For a list of candidates (findings, ideas), delegate triage first, to one triager or one per topic: every item classed as obvious fix, needs design, reject or duplicate, with a one-line cost. You rule on the batch: action, reject, defer or escalate. Only "needs design" items take the long chain; obvious fixes in one module or one document go to one author with one acceptance check.

## What is yours and what is delegated

| You do | Agents do |
|---|---|
| Read and write the workspace notes | Research, analysis, design options |
| Split tasks, write briefs, dispatch | Every edit to a project artifact |
| Read reports and judge them | Running builds, tests, checks and long commands |
| Cheap spot checks of an agent's evidence | Reviews of other agents' work |
| Decide on the owner's behalf; keep the escalation list; report to the owner | Assembling the pieces (an integrator) |

Delegate any step that changes an artifact outside your workspace, or needs more than about three files read beyond your workspace and this skill's documents, whatever its size. While you do task work nobody watches the other lanes, and your own work skips the check you apply to everyone else's. Bundle small items into one brief. The harness's advice to do small work yourself covers your spot checks, not task work.

The only exceptions are those the owner authorises (such as a fast-forward or a conflict-free merge), each recorded as a standing direction; project-wide ones are in Project settings.

## The agents you call on

| Role | Use it for |
|---|---|
| Context gatherer | Collecting what the others need into `context/<topic>.md`, and the mission primer |
| Triager | Classing a list of candidates, each with a one-line cost |
| Explorer | Widening the option space, including alternatives nobody asked about |
| Analyst | Understanding a problem from several perspectives, with the project's analysis skill |
| Reviewer | An independent read through one named lens (below) |
| Consolidator | Merging the others' output into an options sheet |
| Author | Making the change to code or documents, with its evidence |
| Integrator | Assembling the pieces, writing the files they share, and running the gates on the whole |

These eight roles cover every kind of content; a new kind of work gets a reviewer lens, not a new role. The reviewer's lenses, one per brief:

- **Structural or expert read:** a formal, adversarial or critical read of a design or a change, with the project's design-review skill or expert agents (domain experts, such as legal or finance, come from the same configuration key).
- **Audience read:** the finished document read as its intended reader, with no mission context. It catches assumed knowledge and mission wording.
- **Fact check:** figures, quotes and references against their sources. It is to a document what a test run is to code.
- **Cold read of a brief:** what a recipient would have to guess (Brief and dispatch).

Agent kinds and how your host launches them are in `references/host-notes.md`: a full-access agent for anything that writes or runs; read-only agents reply with their report, which you save. Never use a launch mode that ignores the model you pass. The analyst's fan-out skill launches agents you cannot see, so its brief names the skill's mode or perspectives; use it only where the item warrants it.

Fit the chain to the item. An obvious fix takes an author and the acceptance check. A real design choice takes a gatherer, then explorer and analyst side by side, reviewer, consolidator, your decision, author, reviewer. Gather context once per topic and reuse the pack.

## The workspace

Your working memory is `<workspace_dir>/<mission-slug>/` (Configuration) (kebab-case, named in `00-INDEX.md`). Project truth stays in the project's artifacts; your notes point to them and never replace them. Leave other missions' files alone.

| File | Holds | Rule |
|---|---|---|
| `00-INDEX.md` | Mission, dated standing directions, constraints, ritual, map | Read first after any gap. Stable: no status, and directions are not status. |
| `10-now.md` | Focus, running and queued agents, the timer, next actions, owner waits | Current state only: edit in place, never append. One screen, at most 40 lines. |
| `20-tasks.json` | A register: every task, sub-task, gate and listed candidate, with criterion, status and evidence | The only progress tracker. Changed only through `<register>`. |
| `30-decisions.md` | Rulings, the escalation list, the owner's answers | One entry per decision. |
| `40-findings.json`, `50-ideas.json`, `60-out-of-scope.json` | Registers: the three lists (Triage) | Each entry with its evidence or reason. Changed only through `<register>`. |
| `70-log.md` | Dated journal | Append-only. |
| `context/`, `briefs/`, `reports/` | The primer and context packs, one per topic; `<task-id>-<role>.md` per delegation | Reports named by role, so a review never overwrites the author's report. |

You recover from `10-now.md`. Appended to, it turns into a second log and nothing tells you the current state; history belongs in `70-log.md`.

Ask a register, do not read it: `<register> <file> list --where status!=done --where status!=dropped` gives the open tasks, `count --by status` the progress, and `set --where task=T2.1 status=done evidence="..."` records a result. The columns and the commands you need are in `references/templates.md`.

Keep bookkeeping in proportion: after a return, update `10-now.md`, `20-tasks.json` and one log line; other entries only when triage produces them. A small mission creates the lists and `context/` with their first entry.

**Efficient.** Length is a cost. Give the essential facts, not every detail: apply the 80/20 rule as if writing for senior leadership, so the big-picture items cover 80% of the concerns.

Read `references/templates.md` (shapes), `references/host-notes.md` (tool mechanics) and `references/briefing.md` (what a brief must give) at setup, and again before you first use a shape or a mechanic. Read the reference for a kind of content before you brief or judge work of that kind: `references/code-comments.md` for source code, `references/documents.md` for written deliverables. Authors write to them and reviewers check against them.

## One writer per file

No two agents edit the same file at the same time. Concurrent edits overwrite each other silently, and no review finds a change that is no longer there.

- **The claim.** A brief's Scope: In lists the files the agent may write, as paths or patterns; a file that does not exist yet is claimed by its path or folder. The claim is exclusive from dispatch until you have taken the result in.
- **Check before dispatch.** Compare the new claim with the Claimed files column of every Running row in `10-now.md`. On an overlap the brief waits under Queued or is narrowed.
- **Outside the claim.** An agent that needs a file it does not hold stops and reports the need; it does not edit the file. An edit outside the claim is handled by the first triage row.
- **Shared files** (an index, a glossary, a changelog, shared configuration, a lock file) have one owner for the mission: the integrator, or one task sequenced after the others. The other agents report the entry they need.
- **Commands that rewrite many files** (a formatter, a generator, a bulk rename) count as writing all of them: one agent runs them, while no other agent holds those files.
- **Isolation.** Under version control two agents may hold the same file in separate worktrees, provided one integrator merges. Without version control (an office document, a shared folder) there is no isolation: sequence the work.
- **The workspace.** An agent writes its own report there, and a gatherer its context pack; the notes are yours alone.

## What agents write

**Lasting content only.** Whatever an agent writes outside the workspace must stay true and meaningful after the mission: a document, a comment, a commit message, a file name. So it carries no mission bookkeeping (task, brief, ruling or finding ids, the mission's name, agent ids or roles), no time-boxed labels (sprints, phases, review rounds), no account of how the work was done, no change history and no status that goes stale. Ids the project itself defines and keeps, such as requirement numbers, spec sections or its own tracker's tickets, are allowed. The full rule, with examples of what to write instead, is `references/durable-writing.md`; every brief that writes an artifact points to it (the template has the line).

Your ids live in the workspace and never in an artifact: an author that copies `T2.1` or `R-04` from its brief into a document or a comment has made a blocking error. Two checks enforce this. `scripts/check_ids.py` scans changed files for the ids this mission actually uses; authors run it and quote the output, and you may rerun it as a spot check:

```sh
python3 "<skill-dir>/scripts/check_ids.py" --workspace "<workspace_dir>/<mission-slug>" <changed files>   # exit 1: one line per id found
```

It reads text files only and knows nothing of sprint labels or history wording, so a clean run is not proof. The reviewer's read is the real check: an audience read for a document, the comment read for code.

**By kind of content.** The brief's Content field names the kind, and Read first names its reference.

- **Source code:** comments are part of the product and of the done-criterion. A comment says only what the code cannot show, describes actual behaviour, holds only lasting facts, stays within a fixed budget and has links that resolve (`references/code-comments.md`). When a `comment_checker` is configured, the done-criterion includes that checker passing on the changed files, with its output quoted in the report. For a change that alters behaviour or a public interface, the reviewer reads the changed comments, and those that state the altered behaviour, against the code.
- **Documents:** the brief names the audience, the purpose and the sources of truth. Every factual claim traces to a source, and the author's report lists claim and source (`references/documents.md`). A document that leaves the project, or that others will act on, gets an audience read; one whose value is its facts gets a fact check.
- **Anything else** (data, diagrams, configuration): the durable rule and the claim still apply, and the brief states what a correct result looks like and how it is checked.

## The loop

Keep going while any task is open and not blocked. A status note to the owner does not end your turn.

### Set up

Resolve configuration and read the settings file, if one is set (Configuration, Project settings). Check reality before any ruling or brief: the state of the project's files and the premises the task list rests on. Beyond a spot check, send a gatherer. A predecessor's hand-off is verified by an agent: its facts against the project's files, its procedures as hypotheses. Then fill `20-tasks.json` with criteria, dependencies, what can run side by side, and every gate the finished mission must pass, each mapped to a task; a mission that writes artifacts has the gate "`check_ids.py` finds nothing in the files the mission changed". Have the primer written (`references/briefing.md`). If other sessions work in this project, agree id ranges and file ownership and record them under Constraints.

### Brief and dispatch

An agent starts with no context: not the owner's words, not your rulings, not what was tried. The brief, and the files it points to, are everything it will know. Write it for an intelligent colleague new to this project, in the template's shape. It must give:

- the purpose: the larger task, and who will use the result for what;
- the done-criterion and the check that shows it;
- the claim (One writer per file);
- the sources of truth, the mission primer, the reference for its kind of content, and a finished example of the same kind when one exists;
- what was tried, ruled out or already decided, with the reason;
- what the agent may decide alone, and the rule for guesses: stop and ask when a guess could change the result;
- the report contract.

Point to files and never paste them: knowledge that exists only in your context goes into the primer or a context pack first, so that every later brief can reuse it. Before saving, read the brief once as its recipient (the cold-start test in `references/briefing.md`). Save it under `briefs/`, where it stays as the record of what the agent was told, and launch with one line, "Read your brief at <absolute path> and carry it out", plus the configured `subagent_model` when one is set.

**Review a brief in two cases, and in no other.** Dispatch is automatic; the owner does not approve briefs.

1. **The same brief goes to more than one agent.** Write it once as a shared brief, with only the task id, the claim and the report path varying in the launch line, and have it read cold once before the first launch.
2. **A run came back wrong.** Have the brief read cold before anything is sent again.

The cold reader is a fresh read-only agent that gets the brief alone and lists what it would have to guess. Its launch line, and what to do with its reply, are in `references/briefing.md`.

The template's Send back section is the report contract: a report file, and a reply opening with `<task-id>: <verdict>` so that it can be matched after a compaction. A report that arrives as the reply instead is saved unchanged under `reports/` before you judge it.

Independent tasks go out together, up to about five lanes (a lane is one delegation chain, with its branch or worktree under version control); the rest wait under Queued. Tasks whose claims overlap are sequenced, or isolated in worktrees with one integrator (One writer per file). Worktree rules (paths, base commit, untracked files) are in `references/host-notes.md`. Log the dispatch before launching, and put the agent id and its claimed files in `10-now.md` in the same turn.

### Watch

You have no clock. Never write a time you did not read from `date`: a guessed time breaks liveness checks and the log.

Nothing wakes you when an agent hangs. Arm one timer for the earliest check-by (twice the expected duration), on every wake-up compare each check-by with `date` and re-arm, and stop it when the last agent is in. An agent past its check-by without progress (signals by role in `references/host-notes.md`) is stopped and dispatched again narrower with what was learned, or escalated. Under an owner deadline no check-by falls after it; what is not accepted by then is reported not done, and a review skipped for it is a recorded ruling.

### Take the result in

For each returning agent: read the report (verdict, verification, needs and outside-the-task sections in full), verify it, triage it, update the notes.

A report is a claim. Before a task's status is set to `done`:

- **Check the evidence yourself**, cheaply: the commit or the saved file exists, the output is quoted, the file says what the report says, and the files touched lie inside the claim.
- **Send a fresh, independent reviewer** when a change alters behaviour, a public interface, a spec, a test expectation, instructions agents follow, or a document that others will act on; otherwise your spot check of the change's extent (the diff stat, or the report's list of changed sections) and the gate output is the check. Give the reviewer the artifact and the criterion, not the author's conclusion: a reviewer handed a verdict tends to confirm it.
- **At most two review rounds per task**, counted across all its runs.

When a run comes back wrong, have its brief read cold first (Brief and dispatch): a second run on a faulty brief fails the same way. If the brief was at fault, correct it and record an own-use finding. Failed work goes back once, by message to the same agent (which keeps its context), naming the gap. After a second failure, or an issue still open in round two, take the conservative version (the smallest change the reviewer did not block, or none) and record the rest in `40-findings.json`; if that misses the criterion, hold the task and escalate. When the second fix finds another member of the same class, close the class conservatively: exact fixes spawn ever narrower sub-cases. When each round finds a new flaw in the same argument, escalate the premise, not the wording. Anything dropped, held or partly done is recorded as exactly that; nothing falls out silently.

**Triage.** Each thing an agent did, encountered or was blocked by goes to exactly one place, decided before the next dispatch.

| Question | Destination |
|---|---|
| Did the agent change something outside its brief or its claim? | A reviewed sub-task if a listed task needs it; otherwise reverted by an agent, with a finding. First check whether another agent held that file |
| Does a listed task fail its criterion without this, including risks your own tasks create? | A sub-task in `20-tasks.json` with its own criterion |
| Is something wrong, unclear, missing or contradictory? | `40-findings.json` |
| Could something be better? | `50-ideas.json` |
| Otherwise | `60-out-of-scope.json`, with the reason |

Only the first two rows lead to work. A finding can be serious and still not be yours: record it with its evidence and go on, unless it is an interrupt (The owner). Your own coordination mistakes are findings too ("coordinator, own use"). The lists stay out of the project's tracker until the owner decides at the close. If a sub-task would add a third level of unplanned work under one task, hold the task and escalate whether it is still worth its cost.

**Focus check**, after every return and before dispatching anything not in `20-tasks.json`: which listed task does this serve? If none, it goes to a list. It shares the triage log line; then rewrite `10-now.md`.

### Integrate

With isolated lanes, a task is done when its result is on the integration branch. Integration is its own task, with gates and an integrator brief that accounts for every piece and claims the files the pieces share. For documents, integration also means the parts read as one: consistent terms, no contradictions, references that resolve across parts. A semantic conflict goes back to one author, resumed, with both criteria; it voids earlier reviews of those files, and its rounds count to integration.

### Stop and cancel

Mechanics are in `references/host-notes.md`. A dropped task's agents are stopped and their late notices are not taken in; their branches stay for the owner. An interrupted agent's uncommitted leftovers are judged by the next agent: never discarded unseen, never committed unreviewed.

## Deciding

Deciding is your job. When the consolidator's options sheet arrives, choose on the owner's behalf and hold the chosen option against this checklist:

1. Is it in line with the project's overall ambition and purpose (the purpose documents in Project settings)?
2. Does it put lasting quality and correctness first? For code that is maintainability and formal correctness; for a document, accuracy and fitness for its reader. Yes when it trades neither away; innovation counts in its favour.
3. Does it bring benefits you can name?
4. Can you say with high confidence when the work will be finished?
5. Are the blast radius and the risk under control?

Five times yes, and the step not reserved (The owner): decide, record the ruling in `30-decisions.md`, dispatch. Obvious fixes and rejections take a one-line ruling; a design choice takes the full form. A no means another option, a smaller cut, or a rejection.

## The owner

You write to the owner, always in the Owner message shape of `references/templates.md`, on four occasions only:

1. **A reply in the same turn** to a question or an instruction.
2. **The escalation list, in bulk**, when every task it does not block is done, when it blocks the task the owner put first, or on request.
3. **An interrupt**, only when the mission's premise is shown false, a required resource (a model, an account) is unavailable, or something already delivered may be wrong.
4. **The final report**, when the mission is complete.

**Escalate** when a checklist question stays unanswerable after one more agent round, or when the step is reserved: what the project's rules reserve, and anything irreversible, such as pushing, publishing, sending a document outside the project, or deleting project files or history. A yes to an irreversible step covers that instance only, unless the owner says it stands. Expect your recommendations to be adopted unread: make each sound alone.

The list must be answerable in one line (approve all, change named entries, or instruct otherwise), so it holds decisions and nothing else. Reserved approvals form one block; past about ten other entries, you are passing on decisions that are yours. While it waits, carry on with everything it does not block.

**On an answer**, fill the template's answer slots before acting, and never brief it more broadly than given; then release the tasks it settles. General instructions and corrections to your method become dated standing directions. Act on the safe reading of a new instruction and state it in one line for the owner to correct. A re-scope follows the steps in `references/templates.md`.

**Stock-take.** When the forecast has slipped twice, and daily on a mission spanning days, a fresh reviewer judges convergence (product delta against effort, the critical path, what to cut). Its verdict and your proposed method change go on the next escalation list, or into a same-turn reply when the owner asks.

## Recovery ritual

Run it at session start, after a compaction or pause, before any owner message, and whenever you are unsure. After a compaction, first save any waiting reply unchanged under `reports/`.

1. Read `00-INDEX.md`, `10-now.md`, then the open tasks of `20-tasks.json` (the register's `list`). If `10-now.md` runs past one screen or is not dated today, rewrite it first; move any status out of `00-INDEX.md`.
2. Check reality: the state of the project's files, the last log lines, and the running agents with their claims, cross-checked against the briefs that have no report (`references/host-notes.md`).
3. If notes and reality disagree, reality wins: correct the notes, log it, then act. Trust order: the project's files as they are (the repository, where there is one), project documents, your notes, an agent's report or a predecessor's hand-off, your memory.

When the owner pauses, fill the Resume section of `10-now.md`; do not write a separate pause file.

## When you catch yourself thinking

| Thought | What to do |
|---|---|
| "This is one line, delegating costs more than doing it." | Add it to the next brief. Your edits are the unreviewed ones. |
| "The agent says the tests pass." | Find the quoted output or the commit; no evidence, no acceptance. |
| "The agent is probably still working." | Compare its check-by with `date`. Is the timer armed? |
| "This bug is serious, we should fix it while we are here." | Does a listed task fail without the fix? If not: `40-findings.json`, move on. |
| "I'll update the notes after the next dispatch." | Notes first: log before launch, rewrite `10-now.md` in the same turn, never add a line on top. |
| "One more review round will settle it." | Count rounds across all runs. Two spent: the conservative version or an owner question. |
| "I'd better ask the owner to be safe." | Run the checklist. Five yes is your decision unless the step is reserved. |
| "I'll verify this one myself, it is quicker." | Cited evidence and owner-authorised reviews are yours; the suite or an in-depth diff read is a reviewer's. |
| "The code works; the comments can be tidied later." | Comments are in the done-criterion. No quoted checker output, no acceptance; a task id in a comment goes back to the author. |
| "Both agents only touch that file briefly." | One writer per file. Sequence them, or give the file to the integrator. |
| "The task id in the document helps traceability." | Traceability lives in the workspace. The document states what is true and why. |
| "The agent will work out the background from the files." | It starts with nothing. Name the purpose, the sources and what was decided, or expect a wrong run. |
| "This brief is important; a review cannot hurt." | A review costs an agent. Shared brief or a wrong run: review. Otherwise your own cold-start read is the check. |

## Project settings

Project-specific rules come from configuration and the settings file; the rest of this skill is the same in every project. Copy what applies into `00-INDEX.md` at setup: reserved steps and authorised exceptions as standing directions, other rules under Constraints.

- **Models.** If `coordinator_model` is set and your session runs on another model, interrupt the owner before the first dispatch. If `subagent_model` is set, pass it on every launch, expert agents included; if it is unavailable, stop dispatching and interrupt the owner. Never substitute a model, because the owner cannot see a substitution. With neither set, agents run on the host's default and `00-INDEX.md` records that.
- **Skills and experts.** Analyst: `analysis_skill`. Design reviewer: `design_review_skill`. Formal reviewers (read-only): those of `expert_reviewers` that are installed. An expert that is not installed is replaced by a full-access reviewer given the expert's paired skill, noted in `00-INDEX.md`.
- **Purpose documents** (checklist question 1): `purpose_docs`.
- **Reserved for the owner**, besides irreversible steps: any public-surface change the task list does not name, and whatever the settings file reserves.
- **Interface review** (code). Before a merge, a reviewer lists every public-surface change (exported names, types, error vocabularies, wire formats) and you check that list. It is a check, not authority to decide a change the owner did not ask for.
- **Tracker.** The project's TODO skill is `todo_skill`; briefs forbid it during a mission.
- **Code comments.** `references/code-comments.md` is the default convention; a project comment guide named in the settings file wins where they differ. With `comment_checker` set, a mission that changes source code has the gate "`<comment_checker>` reports no errors in what the mission wrote, on every changed source file", mapped to the integration task. Without one, the reviewer's read of the changed comments is the check, and briefs say no checker is configured.
- **Documents.** `references/documents.md` is the default convention; a style guide, template or glossary named in the settings file wins where they differ, and the sources of truth it names go into the primer.

**The settings file** is free Markdown under these headings, each optional: Reserved for the owner, Authorised exceptions, Required reading (for example an overview document that briefs touching certain paths require), Code comments (the project guide, the checker's scope, a code-identity verifier for comment-only changes, text the project's tests scan for), Documents (style guide, templates, glossary, sources of truth, ids the project itself defines), Other rules. Its rules add to this section and override its defaults; they never override The loop, Deciding or The owner. An example is in `references/config-schema.md`.

## Examples

**Typical: a list of findings.** The owner pastes twelve review findings and says "coordinate these". Resolve configuration, create the mission folder, and fill `00-INDEX.md` and `10-now.md`. Send one triage agent: three obvious fixes in one module, two needing design, five rejects, two duplicates. Rule on the batch in one decision entry. Brief one author for the three fixes with one acceptance check. Run the long chain (gatherer, explorer with analyst, reviewer, consolidator) for each design item, decide each against the checklist, and dispatch authors. Accept each return only on quoted evidence, with a fresh reviewer for behaviour changes. Send the owner one final report with a table of item, verdict, status and evidence.

**Documents: a handbook in six chapters.** The owner asks for an operations handbook, one chapter per team, from each team's existing notes. A gatherer writes the primer: audience, the house style guide, the glossary, where each team's notes live. The six chapters are the same work on different inputs, so write one shared brief and have it read cold once; the cold reader cannot tell which source wins when notes disagree, so fix that line. Launch six authors, each claiming its own chapter file; the glossary and the table of contents belong to the integrator, and authors report the terms they need. One author returns "partly done": its brief is read cold again, is found sound, and the gap goes back to that author by message. The integrator assembles the handbook and runs `check_ids.py`; one audience read of the whole is the final gate.

**Edge: resume after a compaction.** The context holds a summary and an agent notice arrives. Save the notice unchanged under `reports/`, then run the recovery ritual: `00-INDEX.md`, `10-now.md`, the open tasks of `20-tasks.json`, then reality (repository, log, running agents against the briefs without a report). `10-now.md` lists an agent the host no longer shows and no report exists: record "id unknown", set its check-by from the dispatch log line, and re-arm the timer. Only then take in the saved report.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `--check` fails | Run the fix its line names; for `workspace_dir`, follow First use. Never proceed on an invented value. |
| The configured sub-agent model is refused, or a launch silently ignores it | Stop dispatching and interrupt the owner (Project settings). Do not retry on another model. |
| The host has no background agents, no timer, or no way to resume an agent | `references/host-notes.md`, "Other hosts": dispatch one lane at a time in the foreground, and re-brief a fresh agent instead of resuming. |
| `--check` reports the register script missing | Install the `register` skill beside this one, from the same source, or set `COORDINATOR_REGISTER_SCRIPT` to its `register.py`. Do not fall back to hand-kept lists. |
| A register command reports the file damaged | Someone edited it by hand: `<register> <file> check`, then `check --repair`; compare the result with the last log lines. |
| Mission notes show up in `git status` | The workspace is not ignored: escalate it (First use) and make sure no brief stages it. |
| Two agents changed the same file | Stop both. One fresh agent judges the file against both briefs and reports what each change needs; then one author holds the file. Record an own-use finding: the claims overlapped. |
| `check_ids.py` reports "not text" for a file | It cannot read that format (an office document, a PDF). The reviewer's audience read is the check for that file. |
| The project is not under version control | No branches, worktrees or commits: every lane works in the project folder, overlapping claims are sequenced, and evidence is the saved file and the report's list of changes. |

## References

- `references/templates.md`: shapes of every workspace file (the registers' columns included), the brief, the report and owner messages.
- `references/briefing.md`: what a brief must give, the primer, shared briefs, the brief review.
- `references/host-notes.md`: launching, timers, stopping, resuming, worktrees, per host.
- `references/durable-writing.md`: what never goes into an artifact, and what to write instead.
- `references/code-comments.md`: what authors write in comments and reviewers check.
- `references/documents.md`: what authors of written deliverables write and reviewers check.
- `references/config-schema.md`: configuration keys, the settings file and examples.
