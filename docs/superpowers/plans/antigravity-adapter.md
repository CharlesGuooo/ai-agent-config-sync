# Antigravity Adapter Implementation Plan

**Goal** Provision the installed Antigravity App and `agy` through the same harness commands as the other agents.

**Architecture** Register an adapter with the shared prompt and JSON machinery. Keep global skill links and use managed copies for workspace skills when discovery needs files inside the workspace. Keep credential expansion in the process that connects to MCP.

**Tech stack** Node.js 20+, the existing `node:test` suite, Antigravity App and CLI shared configuration, and a pinned MCP bridge.

**Spec** [Antigravity harness 适配](../specs/antigravity-adapter.md)

## Constraints

- Preserve the catalog defaults, platform filters, and the Codex-only LSP bridge.
- Keep one credential guard and let the client manage its default permissions.
- Read credentials by variable name at runtime. Use only synthetic credentials in tests.
- Manage only the harness's config entries and workspace copies. Keep user-owned files and report conflicts with local edits.

## Tasks

1. **Adapter and MCP.** In `tests/mcp.test.mjs` and `tests/engine.test.mjs`, exercise the native `serverUrl`, `disabled` entries, environment-only credentials, and shared file merges. Run the tests before registering `lib/agents/antigravity.mjs`, adding `render.antigravity` and updating the catalog, help, and `doctor`. Exercise the bridge with a local Streamable HTTP MCP fixture that requires a synthetic bearer and completes `initialize` and `tools/list`.
2. **Guard.** In `tests/guard.test.mjs`, send `PreToolUse` inputs with `toolCall.args.Path` and `toolCall.args.CommandLine`. Require JSON `deny` with exit 0 for a credential path, ordinary tool use to continue, and the deny reason to omit unrelated command text. Adapt `scripts/hooks/guard.mjs` and rerun the existing Claude Code and Codex cases.
3. **Skills.** Check what the installed clients expose before login. Exercise the workspace copy lifecycle through temporary-home installs and `add` and `remove`. Require copies to stay discoverable inside `.agents/skills`, user files to stay intact, updates to catch local changes, and explicit removal to clean up unchanged managed copies. Use the existing conflict and project exclude mechanisms. Verify that a home directory alias respects the pack boundary.
4. **Rollout.** Update the reference and installation docs. Run the complete suite, repo checks and the local verbose dry run. Apply the planned additions, verify a second run is clean, and check MCP discovery and guard behavior at each available client boundary.
