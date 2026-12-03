# Coordinator host notes: tool mechanics

Read on demand. `SKILL.md` states intent ("launch", "stop", "resume", "arm a timer"); this file maps each intent to a host's tools. Lines marked *not verified* are hypotheses: check once when they matter.

## Host-neutral mechanics

### Agent kinds

| Kind | Can do | Report |
|---|---|---|
| Full-access | writes files, runs commands, loads skills, launches agents | written to `reports/`; short reply |
| Read-only (the configured expert reviewers, search or planning agents) | read, search and web search only | the full report as the reply; you save it |

A gatherer that writes its pack, an analyst, a reviewer with a skill, an author and an integrator are full-access. A triager, an audience reader, a fact checker and the cold reader of a brief only read: any kind will do, and a read-only kind is enough.

### Report files

Observed: writes to `reports/<task-id>-<role>.md` have succeeded when the brief requires the file. Why a write is ever refused is not known; the fallback (the full report as the reply, saved unchanged by you) covers a refusal.

### Durations and stall signals

| Role | Expected | Visible progress | At the check-by |
|---|---|---|---|
| Reviewer, analyst, gatherer, triager, consolidator | 5 to 10 min for a few short files; scale with size | none until the reply | timeout: stop, dispatch narrower or escalate |
| Cold reader of a brief | about 5 min | none until the reply | timeout: stop; launch the brief as it is and note that it went unreviewed |
| Author, integrator | by size of change or number of pieces | changed files, and under version control commits and merges; gate runs | no progress since the last look: stop, dispatch again with what was learned |

For an agent expected to run longer than an hour, the first check is at the expected time, not at twice it; then look for progress at each later wake-up.

### Stopping, resuming, cancelling

- **Stop:** stop the agent by its id, then a log line.
- **Resume:** a message to a finished agent's id continues it with its context: for fix rounds and re-briefs after failed acceptance. An independent review is always a fresh agent.
- **Cancel:** stop and log; save any later notice under `reports/` marked "received after cancellation", unjudged. Leave its branches and worktrees; list them for the owner.
- **Interrupted:** log what it left (under version control the `git status` of its checkout; otherwise the files in its claim changed since dispatch); the next brief names the leftovers to judge. Its claim stays held until they are judged.

### Rebuilding the running set

1. List the running agents with the host's listing tool, if it has one.
2. Every brief without a matching report belongs to an agent that is running, lost, or finished with its reply unsaved; tasks with status `running` and dispatch log lines tell which.
3. A brief whose agent you cannot match: record "id unknown, from briefs/<file>", check-by at the logged dispatch time plus twice the expected duration.

### Worktrees

Worktrees exist only under version control. Elsewhere every agent works in the one project folder and overlapping claims are sequenced.

- *Not verified:* the base commit of a host-made worktree. It may be `origin/<default branch>`, which can lag your local branch, so the brief names the base and the agent first compares `git log -1` with it; a mismatch stops it.
- A worktree lacks git-ignored files (dependencies, the workspace) and untracked files: the agent installs dependencies first; workspace and skill paths in the brief are absolute into the main checkout, project paths are relative to the worktree root; a task that edits untracked or git-ignored files stays in the main checkout.
- Record branch and path in the Running table; the final report lists the remaining ones, and removing them is the owner's call.
- Changing the worktree base in the host's settings needs the owner's consent.

### When the host pulls the other way

- When the host refuses an agent an action, do not route around it: retry once with a narrower brief, otherwise take it to the owner (an interrupt if a required resource is unavailable, else an escalation entry).
- After a login or account change, probe with one small agent before a large dispatch.

### Now-file check

```bash
f="<absolute workspace path>/10-now.md"
wc -l -c "$f"; head -1 "$f"; date +%F
```

Over 40 lines or about 3,000 characters, or a header not dated today: rewrite it before anything else.

## Claude Code

### Deferred tools

`TaskStop` and `SendMessage` may be deferred tools in your session. Load each once with ToolSearch (query `select:TaskStop`, `select:SendMessage`) before its first use.

### Launching an agent

- The Agent tool takes `prompt`, `subagent_type`, `model` and optionally `isolation: "worktree"`. Pass `subagent_model` as `model` every time it is configured.
- Full-access is `subagent_type: "general-purpose"`. Read-only kinds are the installed expert agents (for example `formal-methods-agent`) and `Explore` or `Plan` (no file writes; other tools not verified).
- Agents run in the background; each final message reaches you as a notice. Never read an agent's transcript file: you judge the report and the reply.
- The launch result carries the agent id, which `SendMessage` and `TaskStop` need; write it into `10-now.md` in the same turn.
- `subagent_type: "fork"` inherits your whole context, ignores `model` and runs on your model. Never use it when `subagent_model` is configured, and never for a reviewer; otherwise it suits a task that needs what you already hold, with the short brief of `briefing.md`.

### Liveness timer

- Foreground `sleep` is blocked. A background command re-invokes you when it exits: Bash with `run_in_background: true` running `sleep <seconds>`, where seconds = earliest check-by minus the current `date`.
- Before arming a new timer, stop the armed one, so that only one runs and the single Timer slot in `10-now.md` stays true.
- Record the background task id and fire time in `10-now.md`. *Not verified:* whether a timer armed before a compaction still fires after it; if it fires, only the note says what it was for.
- On every wake-up (timer, agent notice, owner message): read `date`, compare each Running row's check-by, re-arm for the next earliest.
- Cancel with `TaskStop` and the background task's id.

### Stop, resume, list

- **Stop:** `TaskStop` with the agent id. **Resume:** `SendMessage` to a finished agent's id.
- *Not verified:* whether a `SendMessage` to a still-running agent yields a reply. Do not use it as a liveness probe.
- `ListAgents` lists running agents. Only your session has it. *Not verified:* whether agents launched by a sub-agent appear in your `ListAgents`; use the launching agent's check-by for them.

### Worktrees

- Launch with `isolation: "worktree"`; agents do not make their own.
- The Agent tool says a worktree is cleaned up if unchanged. *Not verified:* what happens to one with commits or uncommitted changes.

## Codex CLI

*Not verified as a whole:* this section maps intents to Codex concepts and has not been exercised on a full mission. Verify each mechanic on first use, record what you learn in your own-use findings, and fall back to "Other hosts" for any intent Codex lacks.

- **Launch:** spawn a sub-agent with the brief line as its task. Agents installed from this library's `agents/*.toml` are the read-only experts; a sub-agent with the default role is full-access.
- **Model:** pass `subagent_model` if Codex accepts a per-agent model; otherwise the agent inherits the session model, and `00-INDEX.md` records that. A configured model that cannot be passed is "unavailable" (Project settings).
- **Timer, stop, resume:** if Codex offers no background timer or no way to message a finished agent, use the "Other hosts" rules.

## Other hosts

Any host that can launch sub-agents can run this skill, with three degradations:

- **No background agents:** dispatch one lane at a time and wait for it; the timer is unnecessary, and Running holds at most one row.
- **No timer:** check every check-by at each wake-up (agent notice or owner message); an overdue foreground agent is visible as a stalled turn.
- **No resume:** a fix round is a fresh agent with the original brief, the failed report and the gap named. It counts towards the two review rounds as a resume would.
