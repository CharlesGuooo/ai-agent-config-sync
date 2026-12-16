---

## No safety hook here

This harness's `guard.mjs` hook (which blocks access to files that hold passwords or tokens on Claude Code and Codex) does not run in OpenCode. Confirm before any destructive or irreversible command, and never read credential files (`.env`, `auth.json`, `*.pem`, `id_rsa`, cloud credential stores) unless the user asked you to work on that exact file.
