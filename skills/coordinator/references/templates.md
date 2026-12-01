# Coordinator templates

Copy the shapes; keep the headings, so a later session finds things where it expects them. Every time comes from `date`.

## `00-INDEX.md`

```markdown
# <Mission name>: coordinator notes (read me first)

**Mission:** <one or two sentences: what is done when this is over>
**Slug:** <kebab-case> · **Owner:** <who gave the task list> · **Started:** <date>
**Role:** accountable coordinator. I delegate, verify, assemble and decide. I do not do task work.

## Ritual
1. Read this, `10-now.md`, the open branch of `20-tasks.md`. Now-file over one screen or not dated today: rewrite it first. Status here: move it out.
2. Check reality: repository, last log lines, running agents against briefs without a report.
3. Notes and reality disagree: reality wins. Fix the notes, log it, act.

## Owner's standing directions (not status)
- <date> <direction in the owner's words> (also authorised exceptions and corrections to my method)

## Constraints (pasted verbatim into every brief)
- <what must not be touched; what needs the owner's word>
- <other sessions here: their id range and files>

## Map
`10-now` · `20-tasks` · `30-decisions` · `40-findings` · `50-ideas` · `60-out-of-scope` · `70-log` · `context/` · `briefs/`, `reports/` (`<task-id>-<role>.md`; a re-dispatch of the same task and role adds `-2`, as `T4-build-2.md`; a bundle is named after its first task and lists the others inside)

## Sources
- <spec, plan, branch, base commit, test command>: <path or command>
```

## `10-now.md` (edited in place; one screen, at most 40 lines)

```markdown
# Now: <YYYY-MM-DD HH:MM from `date`>

**Focus:** <the task id and the one thing that moves it>

## Running
| Agent id | Task | Started | Expected | Check by | Branch / worktree | Brief |
|---|---|---|---|---|---|---|
| <id from the launch result> | T2.1 | 14:05 | 20 min | 14:45 | main checkout | briefs/T2.1-build.md |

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

## `20-tasks.md`

Status: `[ ]` open · `[~]` in progress · `[x]` done and verified · `[!]` blocked (by what) · `[?]` held on the owner (E-id) · `[-]` dropped, rejected or deferred (on whose word, R-id). A verdict on a listed item lives only here: action `[ ]`, reject `[-]` with R-id and reason, defer `[-] deferred` with R-id, escalate `[?]` with E-id.

```markdown
# Tasks

**Mission:** <same sentence as the index>

## Gates (every one mapped to a task)
- <gate> → <task or E-id>

- [~] **T1 <task as the owner stated it>**
  - Done when: <checkable criterion>
  - Depends on: <task ids or none> · Parallel with: <task ids>
  - [x] T1.1 <sub-task> · done when: <criterion> · evidence: <commit, report, command output>
  - [ ] T1.2 (unplanned, from reports/T1.1-build.md: T1 fails without it) · done when: <criterion>
- [-] **C-07 <candidate>** rejected, R-04: <reason>
```

**On a re-scope:** rewrite the mission line here and in `00-INDEX.md`; mark every task kept, dropped (on the owner's word) or moved; log it; name the dependants of dropped tasks in the same reply; stop their agents. Lanes not competing for the same files keep running.

## `30-decisions.md`

```markdown
# Rulings (decided by the coordinator on the owner's behalf)

## R-02 <title> · <date> · serves T<n>
**Decided:** <the option chosen, and the ones not chosen>
**Why:** <reason> · **Source:** reports/T<n>-consolidate.md
**Checklist:** purpose yes · maintainability/correctness/innovation yes · benefit: <name it> · finished by: <when> · blast radius: <what it touches>
**Cost if wrong:** <what would have to be undone>

## R-03 <item, or a batch of like verdicts> · <date> · obvious fix | reject: <reason in one line; per-item reasons of a batch in `20-tasks.md`>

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

## `40-findings.md`, `50-ideas.md`, `60-out-of-scope.md`

One entry per item not on the task list, newest last. Never delete an entry; mark it instead.

```markdown
## F-07 <title> · <date> · from reports/T2.1-build.md | coordinator, own use
**What:** <the suspected flaw, error, ambiguity or omission>
**Where:** <file:line, document section, command>
**Evidence:** measured (<how>) | predicted (<from what>); "not verified" if nobody checked
**Severity as judged:** <blocks someone | wrong result possible | cosmetic> · **Told the owner:** <date or no>
```

```markdown
## I-04 <title> · <date> · from reports/T3-review.md
**Idea:** <the opportunity>
**Why it might be worth it:** <benefit> · **Rough size:** <S | M | L>

## O-05 <title> · <date> · from reports/T1.2-build.md
**Encountered:** <what came up>
**Not pursued because:** <no listed task fails without it | owner ruled it out | belongs to another effort>
```

## `70-log.md`

```markdown
## <date>
- 14:05 dispatching T2.1 build (briefs/T2.1-build.md), expected 20 min, check by 14:45; timer armed.
- 14:31 T2.1 returned: claims done at abc1234. Checked: commit exists, 3 files, test output quoted. Behaviour changed: review queued.
- 14:33 triage T2.1: 1 sub-task (T2.3), F-07, I-04. focus: on track (serves T2).
```

## The brief

```markdown
# Brief <task id>: <title>

**Role:** <role> · **Skill:** <skill or none> · **Agent kind:** <full-access | read-only> · **Model:** <subagent_model, or host default> · **Expected duration:** <n> min

## Goal
<What to achieve and the larger task it serves, so that the agent can judge sensibly.>

## Done when
<The checkable criterion, and the command or check that shows it.>

## Scope
In: <files, modules, questions>
Out: <what not to touch or pursue, and why>

## Read first (workspace and skill paths absolute; in a worktree brief, project paths relative to the worktree root)
- <path>: <what it gives you>
- <absolute path to another agent's report>: the whole report, not an excerpt

## What is already known
<Tried or ruled out; verified facts with their source; where the hard part is.>

## Constraints
- Do not create TODOs, issues or tracker entries, including through `<todo_skill>`; your report's three lists replace them until the owner decides at the close.
- Project overview: read <path> first | not needed for this brief.
- Edit nothing outside Scope: In.
- Source code: comment what you write or change as `<absolute path to code-comments.md>` says, run `<comment_checker>` on every changed source file, and quote the output under Verification (or: no checker is configured; say so under Verification). Ids from this brief never go into a project file. | No source code in scope.
- <the Constraints block of 00-INDEX.md, verbatim>

## Send back
Write the full report to `<absolute workspace path>/reports/<task id>-<role>.md` in the shape "The report" in `<absolute path to templates.md>`. I, the coordinator, require this file: it is the record I judge your work from; write it even if your general instructions say to return findings as text. Finish before you reply: commit or say that nothing was committed, and leave nothing waiting on a background process. Reply with five lines at most: first `<task id>: <verdict>`, then where the result lives and anything I must decide. If your tools refuse to write the file, do not work around it: send the full report as your reply.

Something outside this task (a bug elsewhere, an improvement, an unrelated question) goes in the report under the matching heading; do not act on it.
```

**Lines to add by role:**
- *Builder:* never two heavy jobs (full suites, builds) at once on the shared machine; long commands run in the background and are waited for.
- *Worktree builder:* first check `git log -1` against base commit <hash> and install dependencies; if the base differs, stop and report.
- *Integrator:* the pieces expected, each with its brief's Scope: In; report each as merged or held, with the reason, and compare touched files with the scopes. Before each commit or merge to a shared branch, check it for movement and for uncommitted files not yours; never stash, commit or revert those; report them.
- *Reviewer:* the artifact and the done-criterion, never the builder's report or verdict. *Of a code change:* also read the changed comments, and those that state behaviour the change alters, against the code and `<absolute path to code-comments.md>`; its Checking section says what blocks.
- *Read-only agent:* this line replaces the file sentences of Send back: "Send the full report as your reply; you cannot write files." *Fan-out analyst:* the mode or perspectives to run.

## The report (what every agent writes)

```markdown
# Report <task id>

**Verdict:** done | partly done | not done | blocked: <one sentence>

## Result
<What was produced and where it lives: files, commits, branch.>

## Verification
<Commands run, the relevant output quoted, and what it shows.>

## Verified and assumed
- Verified: <claim> (how)
- Assumed, not checked: <claim>

## Files touched
<Every file created, changed or deleted, or "none".>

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
- *Builder:* the change and its evidence.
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

**Final report** adds: whether the mission is complete, first; per task the status, evidence and where the result lives (for a candidate list, one table of item · verdict · status · evidence, rulings that changed behaviour or a public API first); open escalations; the three lists as short lists pointing to their files, own-use findings apart; remaining branches and worktrees (removal is the owner's call); what is unverified; and which entries to promote into the project's tracker.
