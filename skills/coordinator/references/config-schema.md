# coordinator configuration schema

The skill reads its configuration from two scopes:

- **User scope** at `~/.config/coordinator/config.yaml` (or `$XDG_CONFIG_HOME/coordinator/config.yaml`): defaults reused across projects, such as models and skill names.
- **Project scope** at `<project_root>/.coordinator/config.yaml`, where `<project_root>` is detected by `scripts/find_project_root.py`.

Both files are mode `0600` on POSIX. Never commit them; commit the settings file instead if the team shares the rules.

## Resolution order

First match wins, per key:

1. Environment variable `COORDINATOR_<UPPERCASE_KEY>`.
2. Project config (`<project_root>/.coordinator/config.yaml`).
3. User config, for shareable keys only. Project-only keys are never read from this layer.
4. Built-in default.

The coordinator does not read the shared `.agents/dev-skills.yaml` file: its workspace is scratch working memory, not documentation, so a project's `docs_root` must not move it.

## The register script

Not a key. The coordinator keeps its task list and its three lists with the `register` skill's script, found beside this skill at `../register/scripts/register.py`. Set the environment variable `COORDINATOR_REGISTER_SCRIPT` to use a copy elsewhere. `resolve_config.py --register` prints the path in use, and `--check` fails when no script is there.

## Keys

| Key | Scope | Default | Purpose |
|---|---|---|---|
| `workspace_dir` | project-only, path | empty: asked on first use (suggestion `tmp/coordinator`) | Parent of the mission folders. Keep it git-ignored. |
| `settings_file` | project-only, path | empty: no project rules | Markdown file of project rules (below). Must exist when set. |
| `purpose_docs` | project-only | empty: `README.md` | Comma-separated documents stating the project's purpose (checklist question 1). |
| `comment_checker` | project-only | empty: no checker | Command that checks comments; the changed files are appended. |
| `coordinator_model` | shareable | empty: no requirement | Model the coordinator session must run on, in the host's naming. |
| `subagent_model` | shareable | empty: host default | Model passed on every sub-agent launch, in the host's naming (for example `opus` on Claude Code). Never substituted. |
| `analysis_skill` | shareable | `reason-through` | Skill the analyst runs. |
| `design_review_skill` | shareable | `sanity-design-analysis` | Skill the design reviewer runs. |
| `expert_reviewers` | shareable | `formal-methods-agent, type-theory-agent, srs-agent, petri-net-theory-agent, debugger-agent` | Comma-separated read-only expert agents. For non-code work, name the domain experts installed on your host (legal, finance, editorial). |
| `todo_skill` | shareable | `update-todos` | The project's TODO skill, which briefs forbid during a mission. |

Values are single-line strings. `#` always starts a comment, so no value may contain it. Path values may use `~` and `$VAR`; the resolver expands both. Relative paths are relative to the project root.

## Example config

```yaml
# Configuration for the coordinator skill.
# Override any value with env var COORDINATOR_<UPPERCASE_KEY>.
# Scope: project.

workspace_dir: tmp/coordinator
settings_file: .coordinator/project-settings.md
purpose_docs: doc/overview.md, doc/about.md
comment_checker: node tools/check-comments.mjs --quiet
coordinator_model:
subagent_model: opus
analysis_skill: reason-through
design_review_skill: sanity-design-analysis
expert_reviewers: formal-methods-agent, type-theory-agent
todo_skill: update-todos
```

## The settings file

Free Markdown for the rules that do not fit a key. Every heading is optional; the coordinator copies reserved steps and exceptions into `00-INDEX.md` as standing directions and the rest under Constraints. Its rules override the defaults in SKILL.md's Project settings, never The loop, Deciding or The owner.

```markdown
# Coordinator settings

## Reserved for the owner
- The stop-and-consult triggers in `CONTRIBUTING.md` (section "Ask first").
- Approval of any new or changed requirement under `doc/requirements/`.

## Authorised exceptions
- Fast-forward merges of reviewed lanes into the integration branch.

## Required reading
- Briefs for tasks touching `src/`, `doc/requirements/` or plans require `doc/overview.md`; other briefs say it is not needed.

## Code comments
- Full guide: `doc/developer/comment-style.md`. Spelling is British.
- Gate scope: every changed file under `src/`.
- Comment-only change verifier: `node tools/verify-code-unchanged.mjs --base <base commit> <files>`.
- Text that tests scan for: `src/debugger/views.ts` never names `ClauseDB` (write "clause store").

## Documents
- Style guide: `doc/style.md`. Templates: `doc/templates/`. Glossary: `doc/glossary.md`.
- Sources of truth, in order: `doc/requirements/`, then `doc/overview.md`.
- Ids the project defines, which documents may cite: requirement ids (`REQ-…`) and tracker tickets (`OPS-…`).
- Files with one owner per mission: `doc/glossary.md`, `CHANGELOG.md`.

## Other rules
- Never run two full test suites at once on the shared machine.
```

## Manage the configuration

Run from the consuming project:

```sh
# First use, as the skill does it
python3 "<skill-dir>/scripts/configure.py" --scope project --non-interactive --workspace-dir tmp/coordinator

# Interactive, every key
python3 "<skill-dir>/scripts/configure.py" --scope project

# User defaults (shareable keys only)
python3 "<skill-dir>/scripts/configure.py" --scope user --non-interactive --subagent-model opus

# Keep existing values, prompt only for missing ones
python3 "<skill-dir>/scripts/configure.py" --scope project --repair

# Inspect
python3 "<skill-dir>/scripts/configure.py" --print
python3 "<skill-dir>/scripts/resolve_config.py" --check
```
