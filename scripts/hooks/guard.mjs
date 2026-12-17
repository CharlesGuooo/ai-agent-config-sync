#!/usr/bin/env node
// PreToolUse credential guard. Reads the tool-call JSON on stdin and BLOCKS
// (exit code 2 — Claude/Codex show stderr to the model) when a call would read or
// send a file that holds passwords or tokens.
//
// It guards credentials and nothing else: destructive commands are the agent's
// call, and this guard deliberately does not police them.
//
// Shared across agents. Claude sends a file path for Read/Write/Edit; Codex sends
// only `tool_input.command` (for Bash and apply_patch alike), so the command string
// is searched for secret-file paths too. Fails OPEN on anything it doesn't
// understand — a guard that breaks normal work is worse than no guard. It only
// blocks on high-confidence matches.

import { readFileSync, writeFileSync } from 'node:fs';

function readStdin() {
  try { return readFileSync(0, 'utf8'); } catch { return ''; }
}

function block(reason) {
  if (antigravity) {
    writeFileSync(1, `${JSON.stringify({ decision: 'deny', reason })}\n`);
    process.exit(0);
  }
  process.stderr.write(`[guard] blocked: ${reason}\n`);
  process.exit(2);
}

let payload = {};
try { payload = JSON.parse(readStdin() || '{}'); } catch { process.exit(0); }

// Normalise across agents. Antigravity carries arguments inside toolCall.
const antigravity = payload?.hookEventName === 'PreToolUse' && Boolean(payload.toolCall);
const input = (antigravity ? payload.toolCall.args : payload?.tool_input || payload?.toolInput || payload?.input || payload?.arguments) ?? {};
const filePath = input.Path || input.file_path || input.path || input.filePath || input.notebook_path || '';
const raw = input.CommandLine ?? input.command ?? input.cmd ?? '';
// Codex sends a shell call as an argv array; Claude sends one string.
const command = Array.isArray(raw) ? raw.join(' ') : String(raw || '');

// --- files that hold passwords or tokens (block read & write) ---
const SECRET_FILE = [
  /(^|[\\/])\.env(\.[^\\/]*)?$/i,      // .env, .env.local, .env.production
  /(^|[\\/])auth\.json$/i,
  /(^|[\\/])id_(rsa|ed25519|ecdsa)\b/i,
  /\.(pem|p12|pfx)$/i,
  /(^|[\\/])\.?(aws|gcp|ssh)[\\/]credentials?$/i,
  /(secret|credential)s?[\\/]/i,
];
// don't trip on obvious non-secret samples
const SAFE_SUFFIX = /\.(example|sample|template|dist)$/i;

const isSecret = (p) => !SAFE_SUFFIX.test(p) && SECRET_FILE.some((re) => re.test(p));

// 1. A tool call that names the file: Claude's Read/Write/Edit, an MCP filesystem tool.
if (filePath && isSecret(filePath)) block(`access to secret-like file "${filePath}"`);

// 2. An apply_patch payload, which lists the files it touches.
for (const m of command.matchAll(/\*\*\*\s+(?:Add|Update|Delete)\s+File:\s*(.+)/g)) {
  const p = m[1].trim();
  if (isSecret(p)) block(`patch would touch the secret-like file "${p}"`);
}

// 3. A command that names the file: blocked only when the command would read or send its
//    contents. Talking about a secret file (echo, rm, mv, ls, git add, a commit message)
//    is ordinary work and passes.
const READS = /\b(cat|head|tail|less|more|bat|grep|rg|awk|sed|strings|base64|xxd|od|cut|sort|uniq|diff|tee|cp|scp|rsync|tar|zip|curl|wget|nc|ssh|python3?|node|ruby|perl|php|jq|xargs)\b|\bgit\s+(show|diff|log|grep|cat-file|blame)\b/;
if (command && READS.test(command)) {
  // Quotes and the characters around a path (`open('.env')`, `--data-binary=@.env`, `'cat .env'`)
  // are not part of the path, so drop them and look at what is left between them.
  for (const part of command.replace(/["']/g, '').split(/[\s(),=;]+/)) {
    const bare = part.replace(/^[@=]+/, '');
    if (bare && isSecret(bare)) {
      block(`command would read or send the secret-like file "${bare}"`);
    }
  }
}

if (antigravity) writeFileSync(1, '{}\n');
