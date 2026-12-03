# Briefing: what an agent needs, and when a brief is reviewed

Read this before you write your first brief of a mission, and again before a shared brief or a brief review.

An agent starts with nothing. It has not seen the owner's words, your rulings, what was tried, or the other agents' reports. It has the brief, the files the brief points to, and whatever instruction files its host loads by itself, which you cannot rely on. The exception is a forked agent (last section).

## What every brief gives

Each item names the slot of the brief template (`templates.md`) that carries it.

| The agent must know | Slot |
|---|---|
| What to achieve, the larger task it serves, and who will use the result | Goal |
| When it is finished, and the check that shows it | Done when |
| Which files it may write (its claim); everything else is read-only | Scope |
| Where facts come from, in order of precedence | Read first |
| The project: the primer, the glossary, the conventions and the reference for its kind of content | Read first |
| What good looks like: a finished artifact of the same kind, when one exists | Read first |
| What was tried, ruled out or already decided, with the reason, so that it is not reopened | What is already known |
| What it may decide alone and what comes back to you | Constraints |
| What to do when it would have to guess | Constraints (fixed line in the template) |
| What to send back and where | Send back |

**Point, never paste.** A brief names paths and what each gives. Knowledge that exists only in your head or in the conversation (the owner's words, a ruling's reason) is written into the primer or a context pack first, then pointed to. This keeps briefs short and the knowledge reusable.

**Cold-start test.** Before saving a brief, read it once as its recipient. Does every "the …" (the migration, the agreed format, the new layout) resolve inside the brief or a listed file? Is every decision it leans on stated? Could someone holding only this file run the check under Done when? This read is yours and costs no agent.

## The primer

`context/primer.md` holds what every agent of the mission needs, written once: a context gatherer writes it at setup, or you do when you already hold the content. At most about 60 lines:

- what the project is and who it is for, in five lines;
- where things live: the folders and documents that matter to this mission;
- the terms agents will meet, or the path of the glossary;
- the conventions that apply and the documents that state them;
- the commands or checks that show work is sound;
- the owner's standing directions that bind agents.

Every brief lists it first under Read first. When a direction changes, edit the primer in place; briefs do not repeat its content.

## A shared brief

When several agents do the same work on different inputs (one review per module, one summary per document), write one brief and vary only the launch line:

- Save it as `briefs/<first task id>-<role>-shared.md`. Where the brief template has the task id, the claim and the report path, it says "given in your launch line".
- Each launch line carries those three: "Read your brief at <absolute path> and carry it out for task <id>. Your claim: <files>. Your report: <absolute path>."
- The claims are disjoint (One writer per file). Log every launch line, since it is part of that agent's instructions.

## Brief review

A brief is reviewed in two cases and no others:

1. **A shared brief**, once, before its first launch: an error in it is paid for by every agent that reads it.
2. **A run came back wrong** (a verdict other than done, or a result that fails your check or the reviewer's), before anything is sent again: the brief may be the cause, and a second run on the same brief would fail the same way.

The reviewer is a **cold reader**: a fresh read-only agent that receives the brief's path and nothing else. It may open the files the brief lists. It is not told what went wrong and does not see the failed report, since a reader who knows the failure finds only that failure. Its launch line:

> Read the brief at <absolute path> as if it were addressed to you, and open the files it lists as needed. Do not carry it out. Reply in at most 15 lines: (1) what you would have to guess, marking each guess that could change the result; (2) terms or references that do not resolve; (3) instructions that contradict each other; (4) whether you could run the check under "Done when" as written; (5) would you start: yes or no.

Save the reply under `reports/<task id>-brief-review.md`. Expected duration: about five minutes.

**Then:**

- **No guess that could change the result:** the brief is sound. A shared brief launches. After a wrong run, the fault is the agent's: the gap goes back to the same agent by message (Take the result in).
- **At least one such guess:** the brief is at fault. Fix it once, in place, and do not review it again. After a wrong run, message the same agent with what the brief got wrong and the corrected brief's path when most of its work stands; dispatch a fresh agent when the work must be discarded. Record an own-use finding naming the kind of gap, so the next brief of that kind closes it.

A brief review is not one of the task's two review rounds: it judges your instructions, not the work. The wrong run itself counts as before.

## Forked agents

Some hosts can launch an agent that inherits your session's context. It knows what you know, including your conclusions, so it is never a reviewer. Its brief is still written and filed, because the brief is the record and the claim, but it may shrink to Goal, Done when, Scope and Send back. Whether your host's fork honours the configured model is in `host-notes.md`; where it does not, a configured `subagent_model` rules it out.
