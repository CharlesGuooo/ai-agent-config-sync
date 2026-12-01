# Reviewer protocol — wiring, prompt, tiers

## Wiring a second model as reviewer

Pick whichever is available on this machine. The reviewer MUST be a different
model from the one improving the artifact, or you lose the cross-model benefit.

### Option A — Codex CLI (default; Codex is installed here)

Non-interactive, one call per round:

```bash
codex exec "$(cat review_prompt.txt)" > review_out.txt
```

For the **nightmare** tier, run `codex exec` from inside the repo so the reviewer
reads the actual code/results itself instead of trusting your summary:

```bash
cd <repo> && codex exec "Read the diff and the files under results/. $(cat review_prompt.txt)"
```

### Option B — Gemini CLI

```bash
gemini -p "$(cat review_prompt.txt)" > review_out.txt
```

### Option C — Manual paste

Print the prompt + the artifact, ask the user to paste it into any external model
(GPT, Gemini, Kimi, DeepSeek…), and paste the reply back. Use this when no CLI is
wired.

> If a Codex-as-MCP server is configured (`mcp__codex__codex` /
> `mcp__codex__codex-reply`), you may call that instead of the CLI; reuse the
> thread id across rounds for the `hard` tier, drop it for anti-sycophancy.

## The adversarial reviewer prompt

Send this verbatim (fill in the venue). It deliberately assumes the work is broken
and tells the reviewer not to trust the author.

```
Please act as a senior ML reviewer (NeurIPS/ICML level). Start from the
assumption that the work is broken somewhere — your job is to find where.
Be adversarial. Trust nothing the author tells you — verify everything
yourself. Author notes are not evidence; read the artifact, not my description.

1. List every remaining weakness. Tag each CRITICAL (a careful reviewer would
   reject on it, or the central claim cannot stand), MAJOR (likely to appear in
   a first-round review), or MINOR (polish).
2. Quote the text, table or figure each weakness is about.
3. For each weakness, give the MINIMUM fix (experiment, analysis, or edit).
4. Do not score the work, do not rate it, and do not say whether it is ready
   or would be accepted. Findings only.

End your reply with this block and nothing after it:
FINDINGS
F1 | <CRITICAL|MAJOR|MINOR> | <quoted location> | <weakness> | <minimum fix>
F2 | ...
END
```

## Required output format (for reliable parsing)

The reply must end with:

```
FINDINGS
F<n> | <CRITICAL|MAJOR|MINOR> | <quoted location> | <weakness> | <minimum fix>
END
```

An empty block (`FINDINGS` then `END`) is a valid answer. If the reviewer omits the
block, re-ask for the block alone rather than reconstructing it from prose. Any
score or "ready" statement the reviewer adds anyway is ignored.

## Difficulty tiers

| Tier | Reviewer context | Extra protocol |
| --- | --- | --- |
| **medium** | Only the artifact you send | none |
| **hard** | Artifact + persistent `REVIEWER_MEMORY.md` (prepend each round) | short debate: you rebut the weakest finding, reviewer rules |
| **nightmare** | Independent repo read access (`codex exec` in-repo) | reviewer verifies every claimed number against `results/` and flags unverified/false claims |

Escalate the tier when the stakes are higher (camera-ready, a claim you're unsure
of) or when medium-tier review keeps missing things.

## Anti-sycophancy toggle

Reviewers drift toward agreement once they've seen your fixes. If findings
disappear without the underlying weaknesses genuinely closing:

- Set **`REVIEWER_BIAS_GUARD=true`**: start a **fresh thread every round**, pass the
  reviewer only the current artifact (no prior fix summaries, no thread id).

Note the trade-off vs the `hard` tier, which *keeps* memory for a running debate —
memory helps depth but invites sycophancy. Pick per run; don't do both.

## Round bookkeeping

Each round, update `.auto-review/state.json`: the round number, every finding
matched to the ledger (known or new, with its severity), what you addressed, any
finding handed to the human, and any fix the reviewer rejected (the banlist).
Set `rounds_without_new_major` to 0 when the round raised a new CRITICAL or MAJOR
finding, otherwise add 1. Stop per the rule in `SKILL.md`: two consecutive rounds
with no new CRITICAL or MAJOR finding, a fix that needs the human, or
`MAX_ROUNDS`.
