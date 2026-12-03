# Coordinator templates

Copy the shapes; keep the headings, so a later session finds things where it expects them. Every time comes from `date`.

## `00-INDEX.md`

```markdown
# <Mission name>: coordinator notes (read me first)

**Mission:** <one or two sentences: what is done when this is over>
**Slug:** <kebab-case> · **Owner:** <who gave the task list> · **Started:** <date>
**Role:** accountable coordinator. I delegate, verify, assemble and decide. I do not do task work.

## Ritual
1. Read this, `10-now.md`, the open tasks of `20-tasks.json` (the register's `list`, not the file). Now-file over one screen or not dated today: rewrite it first. Status here: move it out.
2. Check reality: the project's files, last log lines, running agents against briefs without a report.
3. Notes and reality disagree: reality wins. Fix the notes, log it, act.

## Owner's standing directions (not status)
- <date> <direction in the owner's words> (also authorised exceptions and corrections to my method)

## Constraints (pasted verbatim into every brief)
- <what must not be touched; what needs the owner's word>
- <files with one owner for the whole mission (index, glossary, changelog) and who holds them>
- <other sessions here: their id range and files>

## Map
`10-now` · `20-tasks` · `30-decisions` · `40-findings` · `50-ideas` · `60-out-of-scope` · `70-log` · `context/` · `briefs/`, `reports/` (`<task-id>-<role>.md`; a re-dispatch of the same task and role adds `-2`, as `T4-author-2.md`; a bundle is named after its first task and lists the others inside)

## Sources
- <spec, plan, sources of truth, style guide, check command; under version control also branch and base commit>: <path or command>
```

## `10-now.md` (edited in place; one screen, at most 40 lines)

```markdown
# Now: <YYYY-MM-DD HH:MM from `date`>

**Focus:** <the task id and the one thing that moves it>

## Running
| Agent id | Task | Started | Check by | Claimed files | Where | Brief |
|---|---|---|---|---|---|---|
| <id from the launch result> | T2.1 | 14:05 | 14:45 | docs/pricing.md, docs/img/pricing-* | main checkout | briefs/T2.1-author.md |

Claimed files: the brief's Scope: In, as paths or patterns; "none" for an agent that only reports. No file appears in two rows unless Where shows separate worktrees. Where: main checkout, a branch or worktree, or the folder for work outside version control.

**Timer:** <background task id> fires <time> (earliest check-by) · or none

## Queued (briefed, not dispatched)
- briefs/T2.3-review.md (waits for T2.1)

## Next (at most 5)
1. <action> (serves T<n>)

## Waiting on the owner
- E-03 <one line> (blocks T4, nothing else)

## Resume from here
<Only when paused. Stopped agents and what each left; where partial reports are; open owner questions; first three actions. Nothing starts until the owner says resume.>
```

## `20-tasks.json` (a register)

A register kept with the `register` skill's script and never edited by hand. Below, `reg` stands for `<register> "<mission folder>/20-tasks.json"` (`<register>` is in SKILL.md, Configuration). One item per task, sub-task, gate and listed candidate, in working order.

| Column | Holds |
|---|---|
| `task` | Your id for the item: `T1`; a sub-task `T1.2`; a candidate `C-07`; a gate `G-1` |
| `parent` | The `task` id it sits under; for a gate, the task it is mapped to; empty at the top level |
| `kind` | `task`, `gate` or `candidate` |
| `title` | The task as the owner stated it. An unplanned sub-task also says where it came from and which task fails without it |
| `done_when` | The checkable criterion |
| `status` | `open` · `running` · `done` (verified) · `blocked` · `held` (on the owner) · `dropped` (rejected or deferred) |
| `depends_on` | Task ids, or empty. Tasks with no dependency between them can run side by side |
| `evidence` | Commit or file, report, check output |
| `note` | What blocks it; the E-id it is held on; the R-id and reason it was dropped on |

```sh
reg init
reg add task=T1 parent= kind=task title="<as the owner stated it>" done_when="<criterion>" status=open depends_on= evidence= note=
reg add task=T1.1 parent=T1 kind=task title="<sub-task>" done_when="<criterion>" status=open --after <id of T1>
reg add task=G-1 parent=T4 kind=gate title="<gate>" status=open
reg list --where status!=done --where status!=dropped --cols task,parent,status,title   # the open tasks
reg get --where task=T1.1                                                               # one task in full
reg set --where task=T1.1 status=done evidence="abc1234; reports/T1.1-author.md"
reg count --by status                                                                   # progress
```

Every gate is an item mapped to a task through `parent`. A verdict on a listed item lives only here: action is `status=open`; reject is `status=dropped` with the R-id and reason in `note`; defer is `status=dropped` with "deferred" and the R-id; escalate is `status=held` with the E-id. A parent is `done` only when its sub-tasks and gates are.

**On a re-scope:** rewrite the mission line in `00-INDEX.md`; set every task kept, dropped (on the owner's word) or moved; log it; name the dependants of dropped tasks in the same reply; stop their agents. Lanes not competing for the same files keep running.

## `30-decisions.md`

```markdown
# Rulings (decided by the coordinator on the owner's behalf)

## R-02 <title> · <date> · serves T<n>
**Decided:** <the option chosen, and the ones not chosen>
**Why:** <reason> · **Source:** reports/T<n>-consolidate.md
**Checklist:** purpose yes · quality/correctness yes · benefit: <name it> · finished by: <when> · blast radius: <what it touches>
**Cost if wrong:** <what would have to be undone>

## R-03 <item, or a batch of like verdicts> · <date> · obvious fix | reject: <reason in one line; per-item reasons of a batch in `20-tasks.json`>

# Escalation list (for the owner, presented in bulk)

## E-03 <title> · status: open | presented <date> | answered <date>
**Problem:** <what is wrong or undecided, in plain words>
**At stake:** <what breaks or blocks, depending on the answer>
**Options:**
- (a) <option> · touches: <files, modules, documents, tests> · for: <benefits> · against: <downsides>
- (b) ...
**Recommendation:** (a), because <reason>.
**Fallback:** <what I take if (a) fails its check>
**Meanwhile:** <what proceeds; a safe default I built, marked revisable, only if it is also the recommendation>
**Why I am not deciding this:** <which checklist question stays open after one more agent round, or which rule reserves it>
**Blocks:** <task ids>
**Answer:** Words: <verbatim, dated> · Reading: <mine, labelled as mine> · Not covered: <what it leaves open> · Scope: <this instance | standing>
```

Before adding an entry, check this list and the owner's earlier messages, so that nothing is asked twice. A direct owner instruction that answers no entry gets the same Words / Reading / Not covered slots, in a ruling of its own.

## `40-findings.json`, `50-ideas.json`, `60-out-of-scope.json` (registers)

Three registers, one item per thing not on the task list, newest last. Never remove an item; set its `mark` instead (for example "promoted to the tracker" or "superseded by F-12"). An item is cited by its prefix and register id: `F-7` is item 7 of the findings, `I-4` of the ideas, `O-5` of the out-of-scope register.

| Register | Columns |
|---|---|
| Findings | `title` · `date` · `source` (`reports/T2.1-author.md`, or `coordinator, own use`) · `what` (the suspected flaw, error, ambiguity or omission) · `where` (file:line, document section, command) · `evidence` (measured: how; predicted: from what; "not verified" if nobody checked) · `severity` (`blocks someone`, `wrong result possible`, `cosmetic`) · `told_owner` (date, or no) · `mark` |
| Ideas | `title` · `date` · `source` · `idea` · `benefit` · `size` (`S`, `M`, `L`) · `mark` |
| Out of scope | `title` · `date` · `source` · `encountered` · `reason` (no listed task fails without it; the owner ruled it out; belongs to another effort) · `mark` |

```sh
<register> "<mission folder>/40-findings.json" init
<register> "<mission folder>/40-findings.json" add title="<title>" date=<date> source=reports/T2.1-author.md what="..." where="..." evidence="measured: ..." severity="cosmetic" told_owner=no mark=
<register> "<mission folder>/40-findings.json" count --by severity
<register> "<mission folder>/40-findings.json" render --cols title,severity,told_owner    # a table for the owner
```

## `70-log.md`

```markdown
## <date>
- 14:05 dispatching T2.1 author (briefs/T2.1-author.md), claim docs/pricing.md, expected 20 min, check by 14:45; timer armed.
- 14:31 T2.1 returned: claims done at abc1234. Checked: commit exists, 3 files inside the claim, check output quoted. Behaviour changed: review queued.
- 14:33 triage T2.1: 1 sub-task (T2.3), F-7, I-4. focus: on track (serves T2).
```

## The brief

```markdown
# Brief <task id>: <title>

**Role:** <role> · **Content:** <code | document | other: name it> · **Skill:** <skill or none> · **Agent kind:** <full-access | read-only> · **Model:** <subagent_model, or host default> · **Expected duration:** <n> min

## Goal
<What to achieve, the larger task it serves, and who will use the result for what, so that the agent can judge sensibly.>

## Done when
<The checkable criterion, and the command or check that shows it.>

## Scope
In: <the files you may write: your claim, held by no other agent while you work; and the questions to answer>
Out: <what not to touch or pursue, and why>

## Read first (workspace and skill paths absolute; in a worktree brief, project paths relative to the worktree root)
- <absolute path to context/primer.md>: the project, its terms and conventions
- <sources of truth, in order of precedence>: <what each settles>
- <the reference for your content: absolute path to code-comments.md | documents.md | none>
- <a finished artifact of the same kind, when one exists>: what good looks like
- <absolute path to another agent's report>: the whole report, not an excerpt

## What is already known
<Tried or ruled out; decisions already made, with the reason, which you do not reopen; verified facts with their source; where the hard part is.>

## Constraints
- Do not create TODOs, issues or tracker entries, including through `<todo_skill>`; your report's three lists replace them until the owner decides at the close.
- Project overview: read <path> first | not needed for this brief.
- Write nothing outside Scope: In. If the task needs a file outside it, stop and say so under Needs the coordinator: another agent may hold that file.
- You decide alone: <what is left to the agent's judgment>. Comes back to me: <what is not>.
- If you would have to guess something that could change the result, stop and reply with the question. A smaller guess goes in your report under Assumed.
- Lasting content only: everything you write outside the workspace follows `<absolute path to durable-writing.md>`. Ids from this brief, the mission's name and process labels never go into a project file, a file name or a commit message. Before you report, run `python3 <absolute path to check_ids.py> --workspace <absolute mission folder> <changed files>` and quote its output under Verification. | You write nothing outside the workspace.
- Source code: comment what you write or change as `<absolute path to code-comments.md>` says, run `<comment_checker>` on every changed source file, and quote the output under Verification (or: no checker is configured; say so under Verification). | No source code in scope.
- <the Constraints block of 00-INDEX.md, verbatim>

## Send back
Write the full report to `<absolute workspace path>/reports/<task id>-<role>.md` in the shape "The report" in `<absolute path to templates.md>`. I, the coordinator, require this file: it is the record I judge your work from; write it even if your general instructions say to return findings as text. Finish before you reply: save your work (under version control: commit, or say that nothing was committed), and leave nothing waiting on a background process. Reply with five lines at most: first `<task id>: <verdict>`, then where the result lives and anything I must decide. If your tools refuse to write the file, do not work around it: send the full report as your reply.

Something outside this task (a bug elsewhere, an improvement, an unrelated question) goes in the report under the matching heading; do not act on it.
```

**Lines to add by role:**
- *Author:* never two heavy jobs (full suites, builds) at once on the shared machine; long commands run in the background and are waited for.
- *Worktree author:* first check `git log -1` against base commit <hash> and install dependencies; if the base differs, stop and report.
- *Integrator:* the pieces expected, each with its brief's Scope: In; report each as merged or held, with the reason, and compare touched files with the scopes; you alone write the files several pieces share. Before each commit or merge to a shared branch, check it for movement and for uncommitted files not yours; never stash, commit or revert those; report them.
- *Reviewer:* the artifact and the done-criterion, never the author's report or verdict, and the lens to read with. *Of a code change:* also read the changed comments, and those that state behaviour the change alters, against the code and `<absolute path to code-comments.md>`; its Checking section says what blocks. *Audience read of a document:* the document, its audience and its purpose, and nothing about the mission; `<absolute path to documents.md>`, Checking. *Fact check:* the document and its sources; same section. *Cold read of a brief:* the launch line in `briefing.md`; no brief of its own.
- *Shared brief:* the title's task id, Scope: In and the report path read "given in your launch line" (`briefing.md`).
- *Forked agent:* Goal, Done when, Scope and Send back are enough (`briefing.md`).
- *Read-only agent:* this line replaces the file sentences of Send back: "Send the full report as your reply; you cannot write files." *Fan-out analyst:* the mode or perspectives to run.

## The report (what every agent writes)

```markdown
# Report <task id>

**Verdict:** done | partly done | not done | blocked: <one sentence>

## Result
<What was produced and where it lives: files, and under version control the commits and branch.>

## Verification
<Commands and checks run, the relevant output quoted, and what it shows. For a document: each added or changed factual claim with its source.>

## Verified and assumed
- Verified: <claim> (how)
- Assumed, not checked: <claim>

## Files touched
<Every file created, changed or deleted, or "none". A file outside your Scope: In is marked as such, with the reason.>

## Needs the coordinator
<Decisions and blockers the done-criterion depends on.>

## Encountered outside the task
### Findings (something looks wrong, unclear or missing; say measured or predicted)
### Ideas (something could be better)
### Out of scope (came up, not pursued)
```

**What each role puts under Result:**
- *Context gatherer:* a context pack in `context/<topic>.md`.
- *Explorer:* options, each with a sketch.
- *Analyst:* an analysis with a conclusion that could be shown wrong.
- *Reviewer:* issues, each blocking or not for the done-criterion.
- *Consolidator:* an options sheet; per option the blast radius, benefits, downsides, effort and open risks.
- *Triager:* every item classed as obvious fix, needs design, reject or duplicate, with a one-line cost.
- *Author:* the change and its evidence.
- *Integrator:* the assembled state, each piece merged or held, and the gate output.

## Owner message (every message to the owner)

```markdown
<Answer line, when decisions are included: "Approve all recommendations, name the entries to change, or tell me to do something else.">

**Where we stand:** done … · held … · next … (three lines at most)
**Forecast:** work and gates left · dispatch rounds left · agents out and when they are due · what moved the estimate, said plainly if it slipped
**Decisions:** one short paragraph per entry, recommendation first; owner-reserved approvals as one block
**My rulings since last time:** one line each, so that any can be overturned
**Words used:** <term>: <meaning>, for terms the owner may not hold in mind
```

**Final report** adds: whether the mission is complete, first; per task the status, evidence and where the result lives (for a candidate list, one table of item · verdict · status · evidence, rulings that changed behaviour, a public interface or a published statement first); open escalations; the three lists as short tables (the register's `render`) pointing to their files, own-use findings apart; remaining branches and worktrees (removal is the owner's call); what is unverified; which entries to promote into the project's tracker; and **worth recording**: the decisions and reasons a future reader of the project would miss, each as one durable sentence with the document it belongs in. Writing them there is the owner's call.
