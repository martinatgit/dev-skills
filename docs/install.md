# Install

The [README](../README.md#install) has the one-line installs for Claude Code and the skills CLI. This page covers everything else: a local checkout, scopes, subagents, configuration, verification, updates and migration.

Claude Code and Codex references were checked on 2026-09-13. Other hosts below retain the previously documented paths; consult their official documentation for current support. Python helpers use the standard library and run with Python 3.10+; tests require 3.11+.

## Step-by-step setup from a local checkout

Use this route to install from a clone, select scopes precisely, or add Codex subagents. The **checkout** supplies the files; the **consuming project** is the project where you want to use them. They are usually different directories.

Prerequisites: Claude Code and/or Codex installed and signed in; Git for checkout updates; Node.js/npm for `npx skills`; Python 3.10+ for repository configuration and agent installers (Python 3.11+ to run the test suite). Commands below use `python`; use `python3` on systems where that is the Python 3 executable. Quoted forward-slash paths work with Python on Windows too. The helpers use only the Python standard library.

### 1. Install skills

From the **dev-skills checkout**, choose your host:

```sh
# Claude Code: personal skills available across projects
npx skills add . -g -a claude-code --skill '*' --copy

# Codex: personal skills available across projects
npx skills add . -g -a codex --skill '*' --copy
```

To install both, use `-a claude-code -a codex` in one command. To choose a subset, replace `--skill '*'` with, for example, `--skill developer-diary update-todos`. Run `npx skills add . --list` to browse first. These commands explicitly copy skills; they do not install the optional subagents below.

For **project-only** skills, change to the consuming project, give the checkout's absolute path, and omit `-g`:

```sh
cd "/path/to/your-project"
npx skills add "/path/to/dev-skills" -a claude-code -a codex --skill '*' --copy
```

| Content | Personal scope | Project scope |
|---|---|---|
| Claude skills | `~/.claude/skills/<name>/` | `<project>/.claude/skills/<name>/` |
| Codex skills | `~/.agents/skills/<name>/` | `<project>/.agents/skills/<name>/` |
| Claude subagents | `~/.claude/agents/<name>.md` | `<project>/.claude/agents/<name>.md` |
| Codex subagents | `~/.codex/agents/<name>.toml` | `<project>/.codex/agents/<name>.toml` |

Here `~` means your user home. Project installs belong in the consuming project, not the dev-skills checkout. The third-party [skills CLI](https://github.com/vercel-labs/skills) defaults to project scope; this repository's Python helpers detect a project root from the working directory.

**Claude alternative: install the whole plugin.** In Claude Code opened in the dev-skills checkout:

```text
/plugin marketplace add .
/plugin install dev-skills@dev-skills
```

This installs the bundled skills and Claude subagents at user scope by default. For project/local scope, use Claude's `/plugin` interface. The suffix is the marketplace name `dev-skills`, not the GitHub owner. For a remotely maintained marketplace, add `martinatgit/dev-skills` instead of `.`. Plugin skills are namespaced, for example `/dev-skills:improve-prompt`. Choose either the plugin route or standalone copies for Claude to avoid duplicate registrations.

### 2. Install optional subagents

Skip this step if you only need skills, or if the Claude plugin already supplies your agents. Install the paired skills first. From the checkout:

```sh
python scripts/install-agents.py -g -a claude-code -a codex --dry-run
python scripts/install-agents.py -g -a claude-code -a codex
```

Keep only the `-a` option for the host you use. Add `--agents improve-prompt-agent` to select one agent. Unknown agent names fail before installation. Identical existing files are skipped.

For project scope, run the script by absolute path **from the consuming project**, without `-g`:

```sh
cd "/path/to/your-project"
python "/path/to/dev-skills/scripts/install-agents.py" -a codex
```

Explicit `-a` options work on a first installation even before destination directories exist. Without `-a`, the installer detects host configuration directories in the project and user home. Codex agents inherit the parent's skill discovery and permissions, and their instructions request the paired skill. This is instruction-driven loading, not Claude's automatic skill preloading.

### 3. Configure each consuming project

Install once at user scope if convenient, but configure output locations separately for each project. Run from the consuming project:

```sh
cd "/path/to/your-project"
python "/path/to/dev-skills/scripts/setup-conventions.py" --non-interactive --docs-root docs
python "/path/to/dev-skills/scripts/setup-conventions.py" --print
```

This creates `<project>/.agents/dev-skills.yaml`:

```yaml
schema: dev-skills/v1
docs_root: docs
```

The shared convention covers `developer-diary`, `update-todos`, `terminology`, and `create-tutorial`. They derive paths under `docs/`, including `developer-diary/`, `TODOs/`, `terminology.md`, and `tutorials/`. Commit this file if the convention should be shared with the team.

Omit `--non-interactive` for a prompt. Repeating setup preserves existing `docs_root` and per-skill settings; supplied flags replace only their corresponding values. For example:

```sh
python "/path/to/dev-skills/scripts/setup-conventions.py" --non-interactive --terminology-filename terms.md
```

The writer normalizes YAML formatting/comments. It preserves parsed skill blocks, including keys it does not offer as CLI options; unsupported top-level keys are outside the shared schema.

For an individual exception, keep your working directory in the consuming project and invoke the relevant script:

```sh
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --scope project --non-interactive --root-dir planning/TODOs
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --print
```

Per-skill user defaults are at `~/.config/<skill>/config.yaml` (or `XDG_CONFIG_HOME`); project overrides are at `<project>/.<skill>/config.yaml`. Use `--scope user` for reusable non-path settings. Output-path settings are project-only. Do not put customization inside installed skill folders.

Resolution is **environment → per-skill project → shared project → per-skill user → default**, per key. Existing project overrides therefore take precedence over a new shared convention. See [the full configuration reference](#per-skill-runtime-configuration) for environment variables and root detection.

### 4. Verify

Open a fresh Claude Code or Codex session in the consuming project. Confirm the selected skills appear, then try `improve-prompt` on a short prompt. Claude plugin users invoke `/dev-skills:improve-prompt`; standalone Claude users invoke `/improve-prompt`; Codex users can explicitly request `$improve-prompt`. If you installed its subagent, explicitly ask the host to use `improve-prompt-agent` too.

Check the effective output path before invoking a skill that writes project artifacts:

```sh
python "/path/to/dev-skills/skills/update-todos/scripts/resolve_config.py" --project-root
python "/path/to/dev-skills/skills/update-todos/scripts/resolve_config.py" --all
```

A directory listing proves files were copied, not that the host loaded them. If discovery fails, check scope, restart the session, and confirm the paired skill is installed.

## Update an existing installation

Use the same installation route and scope as before. Preserve any local edits before replacing installed skill folders. Updating skill code, updating subagents, changing configuration, and moving existing project artifacts are separate operations.

### Skills copied from this checkout

From the checkout, fetch the desired upstream version, then reinstall the affected skills:

```sh
git pull --ff-only
npx skills add . -g -a claude-code -a codex --skill developer-diary update-todos --copy
```

Replace the names with your selection or `'*'`. For project scope, run `skills add` from the consuming project with the checkout's absolute path and no `-g`. A local-source update is an explicit reinstallation; pulling the checkout does not refresh installed copies.

### Skills installed directly from GitHub

If the original source was `martinatgit/dev-skills` through the skills CLI, use its updater:

```sh
npx skills update developer-diary update-todos -g
```

Use `-p` from the consuming project for project-scoped updates. Omit the names to update all skills in that scope, including skills from other repositories. See the [upstream CLI documentation](https://github.com/vercel-labs/skills) for the options supported by your installed CLI version.

### Claude plugin

For a local marketplace, update its checkout first. Then run in a terminal:

```sh
claude plugin marketplace update dev-skills
claude plugin update dev-skills@dev-skills
```

For a project-scoped plugin, add `--scope project` to the plugin update command from that project. Plugins update as a bundle. Start a fresh session after updating. Standalone copies are not updated by plugin commands.

### Separately installed subagents

From the updated checkout, preview and apply a managed update:

```sh
python scripts/install-agents.py -g -a claude-code -a codex --update --dry-run
python scripts/install-agents.py -g -a claude-code -a codex --update
```

Use `--agents <name> ...` to restrict the update. For project scope, keep the consuming project as cwd and omit `-g`.

The installer records hashes of files it installs. Unchanged files are skipped; `--update` replaces tracked files only when their installed contents have not been locally edited. Different untracked files and local modifications are conflicts. The entire planned batch is checked before copying. `--dry-run` creates no files.

For a conflict, inspect the file first. If replacement is intended, rerun the selected operation with `--force`: the previous bytes are backed up and the backup path is printed. See [agent update and recovery details](#agent-updates-and-recovery). Keep the installation manifest with the agents; without it the updater cannot distinguish older installed content from local customization.

### Upgrade from older names or configuration

Older releases used these skill names:

| Old skill | Current skill |
|---|---|
| `formal-methods-expert` | `formal-methods` |
| `debugger-expert` | `debugger` |
| `srs-expert` | `srs` |
| `type-theory-expert` | `type-theory` |

Install the new name, verify it, then remove only the confirmed old registration using the original installer or move the old manual copy outside the host's discovery directories. Check both user and project scopes, and legacy `~/.codex/skills` if you previously installed there. Copying new names does not remove old ones. [The migration reference](#legacy-names) also maps renamed subagents. The agent updater reports obsolete tracked files and never deletes them automatically.

For older `update-todos` configurations, `inbox_wip_limit` and `active_wip_limit` were replaced by `health_tier_guidance_max`. The configuration writer migrates old file keys; the runtime ignores deprecated keys and environment variables. Back up the config and choose the new threshold explicitly if the old limits differ:

```sh
cd "/path/to/your-project"
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --scope project --repair --non-interactive --health-tier-guidance-max 60
```

Here `60` is an example, not a required value. Run separately with `--scope user` if that file also needs migration; update old environment variable names manually. A repair may materialize per-skill defaults that override shared settings, so inspect the resulting file and effective configuration. Migration from blocking WIP limits to advisory health thresholds changes behavior; it is not a one-to-one policy conversion.

Existing per-skill project configurations remain valid and override shared conventions. To consolidate them, remove only the redundant keys after comparing effective values. Changing `docs_root` does not move existing diary, TODO, glossary, or tutorial files: migrate those artifacts deliberately before changing their configured paths.

## Install matrix (per agent × per scope)

| Agent | User scope | Project scope |
|---|---|---|
| Claude Code | `~/.claude/skills/<name>/` | `<project>/.claude/skills/<name>/` |
| Codex | `~/.agents/skills/<name>/` | `<project>/.agents/skills/<name>/` |
| Cursor | `~/.agents/skills/<name>/` or `~/.cursor/skills/<name>/` | `<project>/.agents/skills/<name>/` or `<project>/.cursor/skills/<name>/` |
| Windsurf | `~/.codeium/windsurf/skills/<name>/` | `<project>/.windsurf/skills/<name>/` |
| Goose | `~/.config/agents/skills/<name>/` | `<project>/.agents/skills/<name>/` |

## Manual install (any agent)

Create the appropriate destination from the matrix and copy the complete `skills/<name>` directory into it, including scripts and references. For example, from the checkout in a POSIX shell:

```sh
mkdir -p "$HOME/.claude/skills"
cp -R skills/improve-prompt "$HOME/.claude/skills/"
```

In PowerShell:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE/.claude/skills"
Copy-Item -Recurse -LiteralPath "skills/improve-prompt" -Destination "$env:USERPROFILE/.claude/skills/"
```

These examples are for a **first install**. For a manual update, back up the old skill folder outside every host discovery directory, then replace the folder as a whole. Overlaying files can leave files deleted upstream behind. Never remove unrelated skills. Configuration belongs outside the installed skill, so replacing its code need not overwrite project preferences.

## Claude Code plugin install

In Claude Code running in the checkout:

```text
/plugin marketplace add .
/plugin install dev-skills@dev-skills
```

Alternatively add `martinatgit/dev-skills` for a GitHub-backed marketplace. The plugin includes skills and Claude agents. The default scope is user; select project/local scope through `/plugin`. Skills use the plugin namespace, for example `/dev-skills:improve-prompt`.

The manifest is [marketplace.json](../.claude-plugin/marketplace.json). `dev-skills` is both the plugin name and marketplace name; `martinatgit` is its owner. Avoid installing the same Claude skills both standalone and through the plugin.

For updates, refresh the marketplace then run `claude plugin update dev-skills@dev-skills`; add `--scope project` for a project installation. Update a local marketplace's checkout first. Refreshing a marketplace listing alone is not a substitute for updating the installed plugin.

## Installing agents

The installer handles Claude Markdown and Codex TOML files; it does not install their paired skills. From the checkout:

```sh
python scripts/install-agents.py -g -a claude-code -a codex --dry-run
python scripts/install-agents.py -g -a claude-code -a codex
```

Choose one host if needed. Explicit hosts do not require pre-existing destination directories. Without `-a`, detection considers host config roots in the consuming project and user home. Personal scope is `-g`; otherwise cwd determines the consuming project root. Invoke by absolute path from another project:

```sh
cd "/path/to/your-project"
python "/path/to/dev-skills/scripts/install-agents.py" -a codex --agents improve-prompt-agent
```

Destinations: Claude `<scope>/.claude/agents/<name>.md`; Codex `<scope>/.codex/agents/<name>.toml`. Unknown hosts/names fail before copying. This repository supplies subagent formats only for these two hosts.

Codex agents inherit parent skill discovery and ask to load their paired skill in their instructions. They do not encode Claude's preload list as Codex configuration. Install paired skills at a scope visible to the consuming session. See the [agents guide](agents-guide.md#codex-cli-generated).

## Agent updates and recovery

Use the same host/scope and optionally the same `--agents` selection:

```sh
python scripts/install-agents.py -g -a codex --update --dry-run
python scripts/install-agents.py -g -a codex --update
```

- First installs create missing destinations.
- Identical files are skipped and can be adopted into installer tracking.
- `--update` replaces an older tracked file only when it still matches its recorded installed hash.
- Different untracked files and locally edited tracked files are conflicts; inspect before opting into `--force`.
- `--force` backs up changed existing files before replacing them and prints the backup paths.
- All destinations are checked before planned copies begin. Filesystem errors can still interrupt a batch; this is not a multi-file transaction.
- Dry runs write neither agents, backups, nor tracking data.
- Obsolete tracked names are reported, not deleted. Untracked legacy names require the inventory below.
- `-y/--yes` is retained for command compatibility; the installer has no interactive prompts and it never implies `--force`.

The installer keeps `.dev-skills-install.json` alongside installed agents. Preserve it to retain source/hash tracking. Backups live outside normal agent file names; use the exact path printed by the installer. To restore, preserve the new version if needed and copy the saved bytes back to the original agent file. A restored older version may differ from the manifest and will correctly be treated as a conflict on the next update.

For installations made before tracking existed, identical files are adopted on reinstallation. Different existing files require reviewed `--force` replacement and are backed up. Never overwrite a plugin cache with this installer; update that plugin through its host.

### Legacy names

| Old skill folder | Current skill folder |
|---|---|
| formal-methods-expert | formal-methods |
| debugger-expert | debugger |
| srs-expert | srs |
| type-theory-expert | type-theory |

| Old agent stem | Current agent stem |
|---|---|
| prompt-engineer | improve-prompt-agent |
| formal-methods-expert | formal-methods-agent |
| petri-net-expert | petri-net-theory-agent |
| srs-expert | srs-agent |
| type-theory-expert | type-theory-agent |
| debugger-expert | debugger-agent |

Inspect personal and project skill/agent directories, including `~/.codex/skills` if an earlier manual setup used it. Install and verify the replacement, then unregister the old skill through its original installer, or move a manual copy outside host discovery. Back up local modifications first. The repository does not automatically rename project references or delete old registrations.

## Verifying the install

Start a fresh host session in the consuming project, check skill discovery, and invoke a selected skill. For a plugin installation also check its enabled scope through `/plugin`. If subagents were selected, explicitly dispatch one. Merely seeing a file on disk does not validate host loading.

Inspect configuration from that same project:

```sh
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --print
python "/path/to/dev-skills/skills/update-todos/scripts/resolve_config.py" --project-root
```

## Shared conventions

A project-scope `<project>/.agents/dev-skills.yaml` supplies output conventions for developer-diary, update-todos, terminology, and create-tutorial:

```yaml
schema: dev-skills/v1
docs_root: agent-docs
skills:
  terminology:
    filename: terms.md
```

From the consuming project:

```sh
python "/path/to/dev-skills/scripts/setup-conventions.py" --non-interactive --docs-root agent-docs --terminology-filename terms.md
python "/path/to/dev-skills/scripts/setup-conventions.py" --print
```

Omit `--non-interactive` for interactive setup. Reruns preserve existing parsed `docs_root` and per-skill blocks; only supplied settings change. Omitted `docs_root` defaults to `doc` on first use only. The writer normalizes formatting and comments; unsupported top-level keys are outside the schema. Edit the file to remove an override intentionally.

A missing/wrong schema or malformed file is ignored by runtime with a diagnostic, while the setup writer refuses to overwrite it. `DEV_SKILLS_CONFIG_FILE` can point to an alternate shared file. Shared conventions are intended to be committed with the project.

## Per-skill runtime configuration

Per-key precedence:

1. Per-key environment variable.
2. `<project>/.<skill-name>/config.yaml`.
3. Shared conventions.
4. User config at `~/.config/<skill-name>/config.yaml` (or `XDG_CONFIG_HOME`), non-path keys only.
5. Built-in default.

Skills without shared output conventions, such as reason-through, coordinator and example-skill, skip layer 3. Unresolved output paths trigger the skill's first-use configuration flow. Keep cwd in the consuming project; an installed skill folder is not the consuming project.

```sh
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --scope project --non-interactive --root-dir doc/TODOs
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --scope user --non-interactive --default-expiry-days 60
python "/path/to/dev-skills/skills/update-todos/scripts/configure.py" --print
```

For all four shared-config skills, `configure.py --print` delegates to the runtime resolver and prints effective values. It does not write files. `--scope` selects the file to write, not a filter on runtime precedence. Each skill's `references/config-schema.md` describes its private settings.

Existing project config overrides a new shared convention. Neither setting `docs_root` nor repairing config moves existing project artifacts. The [migration instructions](#upgrade-from-older-names-or-configuration) explain deprecated update-todos keys, explicit repair, and legacy-name cleanup.

### Per-skill env-var overrides

| Skill | Variable | Purpose |
|---|---|---|
| `developer-diary` | `DEVELOPER_DIARY_ROOT_DIR` | Override where the diary tree is read/written. |
| `developer-diary` | `DEVELOPER_DIARY_FEATURE_ROUTING_FILE` | Override the routing-index file path. |
| `developer-diary` | `DEVELOPER_DIARY_NODE_TOKEN_LIMIT` | Override the soft node-size limit. |
| `update-todos` | `UPDATE_TODOS_ROOT_DIR` | Override where the TODO tree is read/written. |
| `update-todos` | `UPDATE_TODOS_HEALTH_TIER_HEALTHY_MAX` | Upper count for the healthy tier. |
| `update-todos` | `UPDATE_TODOS_HEALTH_TIER_GUIDANCE_MAX` | Upper count for advisory guidance. |
| `update-todos` | `UPDATE_TODOS_HEALTH_TIER_STRONG_THRESHOLD` | Count above which guidance is strong (not blocking). |
| `update-todos` | `UPDATE_TODOS_AUTO_MAINTENANCE_ON_RESOLVE` | Enable maintenance on resolve. |
| `update-todos` | `UPDATE_TODOS_DEFAULT_EXPIRY_DAYS` | Override the default expiry horizon. |
| `reason-through` | `REASON_THROUGH_CACHE_DIR` | Override the cache directory. |
| `reason-through` | `REASON_THROUGH_LOG_DIR` | Override the log directory. |
| `reason-through` | `REASON_THROUGH_CACHE_TTL_SECONDS` | Override the cache TTL. |
| `reason-through` | `REASON_THROUGH_MAX_REFINEMENT_PASSES` | Override the refinement-pass ceiling. |
| `reason-through` | `REASON_THROUGH_SPECIALIST_MODEL_TIER` | Override the specialist-model tier hint. |
| `reason-through` | `REASON_THROUGH_ORCHESTRATOR_MODEL_TIER` | Override the orchestrator-model tier hint. |
| `coordinator` | `COORDINATOR_WORKSPACE_DIR` | Override where mission folders live. |
| `coordinator` | `COORDINATOR_SETTINGS_FILE` | Override the project settings file. |
| `coordinator` | `COORDINATOR_SUBAGENT_MODEL` | Override the model passed to every sub-agent. |
| `coordinator` | `COORDINATOR_REGISTER_SCRIPT` | Use a `register.py` elsewhere than the `register` skill beside the coordinator. |
| `example-skill` | `EXAMPLE_SKILL_API_ENDPOINT` | (Reference only.) |
| `example-skill` | `EXAMPLE_SKILL_PROJECT_ID` | (Reference only.) |
| (shared) | `DEV_SKILLS_CONFIG_FILE` | Path to the shared conventions file (default `<proj>/.agents/dev-skills.yaml`). |
| `create-tutorial` | `CREATE_TUTORIAL_TUTORIALS_DIR` | Override where generated tutorials are written. |

### Project root detection

Skills detect a project root by walking up from the current directory looking for any of:

- VCS markers: `.git`, `.hg`, `.svn`
- Language manifests: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `deno.json`, `pom.xml`, `build.gradle`, `build.gradle.kts`, `Gemfile`, `mix.exs`
- Agent config dirs: `.agents`, `.claude`, `.codex`, `.cursor`, `.windsurf`
- Agent manifests: `AGENTS.md`, `CLAUDE.md`, `CODEX.md`

The walk stops at the filesystem root or the user's home directory, whichever first. To debug:

```sh
python "/path/to/dev-skills/template/scripts/find_project_root.py"
python "/path/to/dev-skills/template/scripts/find_project_root.py" --from /some/path
python "/path/to/dev-skills/template/scripts/find_project_root.py" --mark .my-marker  # custom marker
```

## Sources

- [Claude Code Skills documentation](https://code.claude.com/docs/en/skills)
- [agentskills.io](https://agentskills.io/home)
- [OpenAI Codex Skills](https://developers.openai.com/codex/skills/)
- [Cursor Skills documentation](https://cursor.com/docs/skills)
- [Windsurf Cascade Skills](https://docs.windsurf.com/windsurf/cascade/skills)
- [Goose Skills extension](https://block.github.io/goose/docs/mcp/skills-mcp/)
- [`skills` npm package](https://www.npmjs.com/package/skills) ([vercel-labs/skills](https://github.com/vercel-labs/skills))
