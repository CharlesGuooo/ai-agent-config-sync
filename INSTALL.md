# INSTALL — set up the harness on a machine

Audience: an agent or a human on a fresh Windows, macOS or Linux machine.
How it works and why: `docs/harness-v2.md`.

## Prerequisites

| Required | Why |
| --- | --- |
| `git` | Clone this repo. |
| Node 20+ | The installer, the guard/format hooks, and most MCP servers (`npx`). Node 22+ to run the tests; 22.13+ for `doctor --deep` to check Cursor's rules (`node:sqlite`). |
| The agents you want | Install them first. The installer configures agents; it does not install them. |

| Optional | Why |
| --- | --- |
| `officecli` | The `officecli` skill drives it. Install with `npm install -g @officecli/officecli` — **not** the official `install.sh` / `install.ps1` / Homebrew / Scoop installers: they drop a copy of the skill into every agent's skills folder, and those entries are links into this repo, so the copy would overwrite the repo's file. officecli also refreshes those copies by itself after each self-update (`"autoUpdate"` in `~/.officecli/config.json`); turn that off and upgrade with npm, or expect `doctor` to report `skills/global/officecli/SKILL.md` as changed after an update (`git checkout -- skills/global/officecli` restores it). |

## Install

```bash
git clone https://github.com/CharlesGuooo/ai-agent-config-sync.git
cd ai-agent-config-sync
node harness.mjs install --agents claude --dry-run --verbose   # list every change it would make
node harness.mjs install --agents claude                       # then do it
```

Read the dry run before the first real install: nothing the installer replaces or removes is
backed up. On Windows, some skill files sit deep in the tree; clone to a short path (say
`C:\src`) or run `git config --global core.longpaths true` first, or the clone fails with
"Filename too long".

Name the agents you have. The supported names are `claude`, `codex`, `cursor`, `opencode`, `pi`, and
`antigravity`. The installer updates those agents' files and their skills in your home pack folders
(`~/dev-project/`, …). The first install takes every pack. Narrow them with
`--packs dev,research`. A later `install` without `--packs` (to add an agent, say) keeps the packs
this machine already has.

Close Claude Code before installing if you can: while it runs it rewrites `~/.claude.json`, and it
can drop an entry the installer has just written there.

The clone is the source of skill links and generated copies, and its `.local/` holds this machine's
install state. Pick a stable place before installing. To move it later, move
the whole folder and run `node harness.mjs update` from the new place. For a fresh clone, copy
`.local/` over from the old one, and remove or rename the old clone before running `update` from
the new one; while the old clone exists, every skill link into it is a conflict (settle them with
`node harness.mjs resolve repo all`). Without `.local/`, `update` finds nothing installed; run
`install --agents …` again and expect conflicts for the instruction blocks and hooks, which name
the old path — settle them as on a first install (below).

Install from the main checkout, never from a `git worktree` — the installer refuses, because the
worktree would become what your agents run.

### Personal preferences

Enable the [personal profile](profiles/personal.json) once per machine for Claude Code, Codex, or both.
It sets the default models, reasoning levels, and unattended permissions. Claude uses
`bypassPermissions` and Codex uses `approval_policy = "never"` with full access.
For Codex, the profile follows the permission setting already in use. It supports both
`sandbox_mode` and `default_permissions`.

Codex starts both Standard and Plan with Astra at `max`. Press `Ctrl+X`, then a number
to change the model and reasoning effort for the current session.

| Key | Model | Reasoning effort |
| --- | --- | --- |
| 1 | Astra | `max` |
| 2 | Astra | `persistent` |
| 3 | Astra | `xhigh` |
| 4 | Sol | `max` |
| 5 | Sol | `xhigh` |

Switching models in either mode changes the model in both. Codex CLI tracks reasoning
effort separately for each mode. To match the effort, select the same preset after
switching modes. For example, if you see Sol with a leftover `persistent` setting from
Astra, press `Ctrl+X` and choose `4` or `5`. Sol 6.2 doesn't support `persistent`.

```bash
node harness.mjs install --agents claude,codex --profile personal --dry-run --verbose
node harness.mjs install --agents claude,codex --profile personal
```

`update` remembers each agent's choice. Once Codex refreshes its local model catalog,
the next harness update selects the newest available Astra and Sol versions that support
the configured reasoning levels. If the catalog is unavailable, the harness uses its last
selection or the profile's initial defaults.

Use `resolve keep <id>` for a local preference you want to keep. To stop using the profile
for selected agents, preview `install --agents claude,codex --profile none --dry-run --verbose`.
Opting out removes unchanged managed preferences and reports conflicts for preferences edited locally.

### Coming from the old sync scripts

On a machine that the v1 `sync` scripts set up, `install` also takes out what they left behind,
and only what is recognisably theirs: the copies in your home (`~/HARNESS.md`, `~/PLAYBOOK.md`,
`~/.agent-hooks/`, `~/MCP-Templates/`), their hook entries and whole-file configs, and skill copies
identical to the repo's, which become links. A skill copy you changed is a conflict instead,
except in v1's mirror in `~/.opencode/skills`: that one is removed even where a skill differs
(`install --dry-run --verbose` labels those "differs from the repo's copy").
`~/.agent-hooks/` goes only once no agent's hooks still run it: install only some agents and it
stays, with a note naming the agents still using it.
An instruction file v1 wrote (the ones with `<!-- SKILLS:BEGIN -->` markers, such as
`~/.claude/CLAUDE.md`) is replaced whole: copy any lines of your own out of it first.
`install --dry-run --verbose` lists every one of these first; none of them is backed up.

## After installing

- **Codex** runs a new or changed hook only after you trust it. After the first install, and after
  anything that changes the hook command (moving the clone), open Codex and approve the hooks the
  installer wrote; the installer prints a note when that is due.
- **Cursor** reads global rules only from its settings, not from a file. Paste
  `.local/cursor-rules.md` (in this clone) into **Cursor Settings → Rules → User Rules**, and again
  whenever the installer says it changed. `node harness.mjs doctor --deep` tells you when it is
  missing or out of date.
- **Cursor, OpenCode and Pi** get no guard hook; their instructions tell them to confirm
  destructive commands and to leave credential files alone instead.
- **Claude Code**: the installer turns on four LSP plugins but does not install them;
  `doctor --deep` names the missing ones and the `/plugin install` command for each.
- **Antigravity** uses the same `~/.gemini/config/` for the App and `agy`. Sign in with your Google
  account. `agy mcp list` shows configured entries, and `/mcp` shows connection status in a session.
  Run `update` to refresh the workspace skill copies in `.agents/skills/`. Edit the source skills in
  the clone so the changes carry to every agent. A copy's `.ai-agent-config-sync-copy` file shows the
  source path for commands that need sibling skills or repository files. The client controls its own
  permission settings.

## Environment variables for MCP

API keys are read from the environment, never written into files. This table is every variable
`mcp/catalog.json` refers to; nothing reads a `.env` file. A server that is off by default needs its
variable only once you turn it on.

| Variable | Used by | Server on by default? |
| --- | --- | --- |
| `GITHUB_PERSONAL_ACCESS_TOKEN` | `github` | yes |
| `BRAVE_API_KEY` | `brave-search` | yes |
| `SUPABASE_ACCESS_TOKEN` | `supabase` | no |
| `SUPABASE_PROJECT_REF` | `supabase` (part of its URL) | no |
| `EXPO_TOKEN` | `expo-mcp` | no |
| `REVENUECAT_API_V2_KEY` | `revenuecat` | no |

Windows (PowerShell):

```powershell
[Environment]::SetEnvironmentVariable('BRAVE_API_KEY', '<value>', 'User')
```

A terminal that was already open does not see the new value: open a new one before `install` or
`update`, and restart your agents.

macOS / Linux: add `export BRAVE_API_KEY=<value>` to `~/.zshrc` or `~/.bashrc`, then open a new
terminal (or `source` the file).

Codex and Pi cannot read variables inside a URL, so `SUPABASE_PROJECT_REF` is filled in at install
time: set it before `install` or `update`. Until then their `supabase` entry is left as it is,
quietly, because the server is off by default (a server that is on by default gets a warning).
`node harness.mjs doctor` lists the variables that servers which are on by default need and that
are not set.

Antigravity reads credential and endpoint variables when its MCP processes start. Give the desktop
app an environment that contains Node on `PATH` and the variables in the table. On macOS, that is the
GUI launch environment. Restart the app after changing it. `agy` inherits the launching terminal's environment.

## Conflicts on the first install

On a machine that already has its own settings, the first install can list conflicts: where it
wants to write, it found a value it did not write, so it left that alone. Go through them
(`node harness.mjs resolve` lists them):

- a value you set on purpose — OpenCode's `lsp` set your own way or to `false`, a Claude LSP
  plugin you switched off: `node harness.mjs resolve keep <id>`;
- anything else: `node harness.mjs resolve repo <id>`, or `resolve repo all` once only those are left.

## Keeping it current

```bash
git pull
node harness.mjs update          # re-apply for the agents and packs installed here
node harness.mjs doctor          # drift, conflicts, leftovers, missing variables
```

To see which vendored skills have moved on upstream since the repo last took them, run
`node harness.mjs upstream` (it reads `skills/sources.json` and asks GitHub; with `GITHUB_TOKEN` or
`GITHUB_PERSONAL_ACCESS_TOKEN` set it can make more than 60 lookups an hour). It only reports;
taking an update is a change to the repo, made and reviewed like any other.

`update` keeps the packs this machine has, so a pack the repo gains later is not added on its own.
To take it, name all the packs you want: `node harness.mjs install --agents <yours> --packs dev,research,media`
(`node harness.mjs help` lists the pack names).

`--dry-run` on `install`, `update`, `resolve` or `uninstall` shows what would change and writes
nothing; `--verbose` lists every change instead of a count per kind.

If something the repo manages was changed on this machine, `update` leaves it alone and lists it
as a conflict:

```bash
node harness.mjs resolve                 # list conflicts and the items kept on this machine
node harness.mjs resolve repo <id|all>   # take the repo's version
node harness.mjs resolve keep <id|all>   # keep this machine's version and stop managing it
```

`all` settles only the conflicts listed right now; it never undoes an earlier `keep`. To hand a
kept item back to the repo, name it: `resolve repo <id>`. A kept item is also managed again on its
own once the machine's version matches the repo's.

An entry that has disappeared from a config (a running Claude Code can write `~/.claude.json` over
it) is a conflict too: `resolve repo <id>` puts it back.

`node harness.mjs doctor --deep` also starts the installed agents (`opencode debug skill`,
`codex debug prompt-input`) to see which skills they really load, compares Cursor's pasted rules
with `.local/cursor-rules.md`, and checks Claude's LSP plugins. OpenCode v2 has no `debug skill`:
there it asks OpenCode's background server (`opencode api GET /api/skill`), which starts the server
if it is not running. The agents may write their own logs and caches while it runs.

## When a run stops with an error

The message names the file. Fix it and run the command again; nothing is recorded as done until a
whole run succeeds. On Windows, a config file with the Hidden attribute cannot be rewritten in
place (`EPERM`): unhide it (`attrib -h <file>`) first. More known limits: `docs/harness-v2.md`.

## Removing an agent

```bash
node harness.mjs uninstall --agents codex
```

Removes that agent's skill links, unchanged managed copies, and the settings it owns. Your own content stays. A
file or entry you changed since it was installed is left as it is, and the report says so. For
Cursor, also take the pasted rules out of Cursor Settings → Rules.

## Installed beside the harness: LSP for Codex (off by default)

Codex has no LSP mechanism of its own (Claude has LSP plugins, OpenCode a native `lsp` setting,
Cursor its editor). The catalog therefore carries one server, `lsp`, **off by default and for Codex
only**: [lsp-mcp-server](https://github.com/ProfessioneIT/lsp-mcp-server) (MIT), a bridge that starts
a language server per file and exposes 29 tools (definition, references, hover, diagnostics,
rename, call hierarchy, …). The other agents skip it.

It needs the language servers themselves on the `PATH` Codex runs with. Out of the box the bridge
uses `typescript-language-server` (or a workspace's own TypeScript 7), `pylsp`, `rust-analyzer`,
`gopls`, `clangd`; to use another server, or a language it does not know (Swift, for one), write
`~/.lsp-mcp.json`:

```json
{ "servers": [
  { "id": "python", "extensions": [".py", ".pyi"], "languageIds": ["python"],
    "command": "pyright-langserver", "args": ["--stdio"],
    "rootPatterns": ["pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "Pipfile"] },
  { "id": "swift", "extensions": [".swift"], "languageIds": ["swift"],
    "command": "sourcekit-lsp", "args": [], "rootPatterns": ["Package.swift", "*.xcodeproj", "*.xcworkspace"] }
] }
```

A language server without its toolchain gives nothing: `gopls` needs `go`, `rust-analyzer` needs
`cargo`. Turn it on for one run with `codex -c mcp_servers.lsp.enabled=true`, or for good:

```bash
# in ~/.codex/config.toml, under [mcp_servers.lsp]:  enabled = true
node harness.mjs resolve keep codex:mcp:lsp   # the harness then leaves this machine's setting alone
```

It adds those 29 tool definitions to every session, which is why it is off by default.

## Installed beside the harness: graphify

graphify ([Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify), Apache-2.0) turns a
codebase into a knowledge graph an agent queries instead of grepping (`/graphify .` in a project).
Its skill differs per agent, so its own installer puts it in each agent's global skill folder
instead of a link from this repo:

```bash
uv tool install graphifyy
graphify install --platform windows   # Claude Code on Windows; `claude` elsewhere
graphify install --platform codex
graphify install --platform pi
graphify install --platform opencode  # from a scratch folder: it writes .opencode/plugins/graphify.js into the current directory
```

The Claude install also appends a four-line `# graphify` block to `~/.claude/CLAUDE.md`, after the
harness markers, which `update` leaves alone. Cursor has no global install: run
`graphify install --platform cursor` inside a project to add it there. To upgrade, run
`uv tool upgrade graphifyy` and the same `graphify install` lines. Set up with 0.9.92 on 2026-10-20.

## Installed beside the harness: skills this repo may not republish

Two skills are not in this public repo, because their terms do not allow republishing them:
Anthropic's `pdf` (© Anthropic, all rights reserved) and Remotion's `remotion-best-practices`
(its repository grants no licence). They were here until 2026-12-01 and are in the git history. To
use one on a machine, keep it in a folder outside the clone and link it into each agent's skill
folder. `update` removes only links that point into the repo, so these stay:

```powershell
# Windows: one folder for both, then one junction per agent
New-Item -ItemType Junction -Path "$HOME\.claude\skills\pdf" -Target "$HOME\local-skills\pdf"
# likewise ~\.codex\skills, ~\.config\opencode\skills, ~\.cursor\skills, ~\.pi\agent\skills;
# remotion-best-practices goes in ~\dev-project\<.claude|.codex|.cursor|.opencode|.pi>\skills
```

`pdf` comes from [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/pdf)
under your agreement with Anthropic; Claude Code also offers it as the `anthropic-skills:pdf`
plugin skill. `remotion-best-practices` comes from
[remotion-dev/skills](https://github.com/remotion-dev/skills). This machine keeps both in
`C:\Users\PC\local-skills\`.

## Do not install

- **`claude-mem` — do NOT install it.** Retired 2026-07 (unused in practice). Never add it back
  to this repo or to a machine.
- Anything not described here or in `docs/harness-v2.md`.
