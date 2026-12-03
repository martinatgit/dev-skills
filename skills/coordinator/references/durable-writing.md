# Durable writing: what goes into anything that outlasts the mission

Read this when your brief has you write, change or review a project artifact of any kind: a document, source code and its comments, a commit message, a file or heading name, a slide, a spreadsheet. It applies to everything outside the coordinator's workspace. Inside the workspace (briefs, reports, notes) ids and process wording are welcome.

**The test.** A reader a year from now, who never heard of this mission, opens the artifact alone. Every sentence must still be true and still mean something to them.

## What never goes in

- **Mission bookkeeping:** ids from your brief (such as `T2.1`, `R-04`, `F-07`), the mission name or slug, brief and report names, agent ids, and role names used as actors ("the reviewer found", "the coordinator decided").
- **Time-boxed process labels:** sprint numbers, phases, iterations, waves, review rounds, milestone nicknames.
- **How the work was done:** "as discussed", "per the review", "as requested", "following the analysis", who asked for it.
- **Change history:** "now", "previously", "no longer", "fixed", "added", "new", "updated to", "since".
- **Status that goes stale by itself:** "not yet", "pending", "in progress", "to be done next", counts that change as work continues.
- **Links into the workspace.** It is scratch memory and will be gone. If the artifact needs a fact that lives only in a workspace note, state the fact.

Two kinds of artifact exist to record change or status, and they keep that job: a changelog, release note or commit message describes the change, and a status report states status with its date. They still carry no mission bookkeeping and no process labels.

## What is allowed

Ids and names the project itself defines and keeps: requirement and clause numbers, spec sections, version numbers, and tickets in the project's own tracker where the project's convention cites them. The check: can the future reader look it up in the project? When your brief does not say that an id belongs to the project, treat it as mission bookkeeping.

A date is allowed when it is a fact of the content (a contract's effective date, a measurement's date), never as a marker of when you worked.

## Write the lasting fact instead

| Kind | Not durable | Durable |
|---|---|---|
| Document | "As agreed in sprint 14 (T3.2), refunds now go through finance." | "Refunds are approved by finance, because only finance can see the customer's payment history." |
| Document | "This section was reworked after the review; open points are pending." | State the content. An open point that matters to the reader is written as a known limitation: "The policy does not cover resellers." |
| Commit message | "T2.1: fixes from review round 2" | "Reject empty order lines at import; they produced zero-value invoices" |
| Code comment | "Added for R-04; previously returned null." | "Returns `pending` while the ledger is locked, so callers can retry." |
| File or heading name | `pricing-v2-final-agentB.md` | `pricing.md` |

The pattern: drop who, when and in which round, and keep what is true and why.

## Checking

**Author.** Before you report, reread what you wrote against the list above. When your brief names an id check command, run it on every file you changed and quote its output under Verification; a hit in what you wrote is removed before you report. The check finds this mission's own ids only. Process labels, history wording and stale status take your own read.

**Reviewer.** Read the changed text as the future reader. Blocking: anything under "What never goes in" that the change wrote. Wording of that kind that was there before the change is a finding, not a block.
