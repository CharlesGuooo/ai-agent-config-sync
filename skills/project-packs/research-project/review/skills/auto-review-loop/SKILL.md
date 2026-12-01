---
name: auto-review-loop
description: >-
  Iteratively improves YOUR OWN research artifact (paper draft, experiment writeup, or codebase)
  by having a DIFFERENT model review it adversarially each round, until two rounds in a row raise
  no new critical or major finding, or a round cap is hit. Use for cross-model or unattended
  review: "review my paper with GPT/Codex", "cross-model review", "research in sleep",
  "overnight improvement loop", "have another model red-team this and iterate". Needs a second
  model reachable from this machine (Codex CLI, Gemini CLI, or manual paste). Distinct from
  paper-stress-test, a one-shot self-review by this same model.
allowed-tools: Read Write Edit Bash
compatibility: "local-tools — needs a SECOND agent CLI on PATH to be the reviewer (codex, or claude when the session itself is Codex). No API key of its own; it spends whatever that CLI spends."
metadata:
  category: research
  tags: [autonomous, cross-model, review-loop, adversarial, codex, iteration]
  source: >-
    Distilled from `wanshuiyin/Auto-claude-code-research-in-sleep` (ARIS, MIT) —
    its `auto-review-loop` + `research-wiki` patterns. Adapted to a lean, bounded,
    dependency-light loop; ARIS's GPU-experiment queue and forensics engine are
    intentionally out of scope. Its numeric-score stop rule was replaced by a
    severity-based one, and a change of thesis or selected idea stops the loop.
---

# Auto Review Loop (cross-model adversarial improvement)

Improve an artifact by looping: **a different model reviews → you fix → it
re-reviews**, until new serious findings stop appearing or a round cap is hit.
The whole point is **heterogeneous** review — one model reviewing its own work
only samples its own blind spots (predictable noise); a *different* model
reviewing is genuinely adversarial and catches what self-review can't.

**Precondition:** a second model must be reachable from this machine. If none is,
this degrades to single-model self-review — use `paper-stress-test` instead.
See `references/reviewer-protocol.md` for wiring (`codex exec` is the default
since Codex CLI is installed here; Gemini CLI or manual paste also work).

**No numbers.** The reviewer never scores the work and never declares it ready.
It lists findings, each tagged `CRITICAL`, `MAJOR` or `MINOR`. A score invites
the loop to chase the number; a finding names the thing to fix.

## The loop

Bounded at **`MAX_ROUNDS` (default 4)**. Each round:

1. **Review** — send the current artifact to the reviewer model with the
   adversarial prompt (`references/reviewer-protocol.md`). The reviewer returns
   severity-tagged findings, each with a quoted location and a minimum fix.
2. **Parse and match** — read the `FINDINGS` block (rules below) and match each
   finding against the ledger in `.auto-review/state.json`: it is either a known
   finding (same weakness, raised in an earlier round, open or fixed) or **new**.
   When unsure, count it as new.
3. **Decide** — apply the stop rule.
4. **Improve** — address the open findings (orchestrate existing skills — see
   below), unless the fix needs the human (next section). Record what you changed.
5. **Re-review** — next round on the improved artifact.

## Stop rule (exact)

```
if round_new_critical_or_major == 0 for the last 2 consecutive rounds:  STOP → report
elif rounds_used >= MAX_ROUNDS:                                          STOP → report open findings (do NOT loop forever)
elif a fix needs the human (next section):                               STOP → hand over
else:                                                                    CONTINUE
```

"New" is decided by your ledger, not by the reviewer's say-so. A finding the
reviewer repeats from an earlier round is open, not new. Never drop, merge or
downgrade a finding to make a round look clean.

Stopping is not approval. The report lists every finding still open, by
severity, and the human decides what happens next.

## When a fix needs the human

Stop the loop and hand over — do not apply the fix — when the minimum fix would:

- **reframe the paper's thesis**: its headline claim, its contribution
  statement, or what the paper says it is about;
- **change the selected idea**: a different method, a different problem, or a
  pivot to another kind of paper;
- **strengthen a claim beyond the project's claims licence**
  (`CLAIMS-LICENCE.md`, from `claim-calibration`), when there is one;
- **need a new experiment or run**: running experiments is never part of the
  automatic loop.

Report the finding, the reviewer's proposed fix, and why it needs a decision.

## Parsing the reviewer output

- The reply must end with a `FINDINGS` block, one finding per line:
  `F<n> | <CRITICAL|MAJOR|MINOR> | <quoted location> | <weakness> | <minimum fix>`.
- Severity is matched exactly (case-insensitive). A finding with no recognisable
  severity counts as `MAJOR`.
- A score, a grade or a "ready / accept" line in the reply is ignored, never parsed.
- No `FINDINGS` block: re-ask for the block alone; never infer one from prose.

## The "improve" step — orchestrate, don't reinvent

Route each finding to the skill that owns it:
- Structure / flow / unclear contribution → **paper-writing**
- Unsupported claim / missing ablation / rejection risk → **paper-stress-test**
- Missing prose / a section to draft → **paper-writing**
- Wording / de-AI / tense / LaTeX / bib → **latex-paper-en**
- Fabricated or wrong citation → **bibtex-manager**

Do the minimum fix the reviewer asked for. Don't gold-plate beyond the finding.

## State, ledger and the failed-fix banlist

Persist loop state to `.auto-review/state.json` (resumable, and prevents churn):

```json
{"round": 2, "max_rounds": 4, "reviewer": "codex/gpt-5.x", "thread_id": "...",
 "rounds_without_new_major": 1,
 "findings": [
   {"id": "W1", "severity": "MAJOR", "first_round": 1, "status": "fixed",
    "summary": "no budget-matched baseline", "change": "added row to Table 2"},
   {"id": "W2", "severity": "CRITICAL", "first_round": 2, "status": "handed-over",
    "summary": "headline claim exceeds the licence", "change": null}],
 "rejected_fixes": ["move the ablation table to the appendix — reviewer said it hides the key evidence"]}
```

**Never re-propose a fix the reviewer already rejected** — keep it in
`rejected_fixes` as a banlist so the loop doesn't oscillate on the same idea. This
is the single most important guard against an unattended loop spinning.

## Difficulty tiers (how hard the reviewer probes)

- **medium** (default) — reviewer judges from the artifact you send it.
- **hard** — reviewer keeps a persistent `REVIEWER_MEMORY.md` across rounds and you
  run a short debate (you rebut, reviewer rules).
- **nightmare** — reviewer reads the repo **independently** (e.g. `codex exec` with
  read access) and verifies your claimed numbers against the actual result files.

Full tier wiring is in `references/reviewer-protocol.md`.

## Running unattended (safely)

- The loop is **bounded** (`MAX_ROUNDS`) and **resumable** (`state.json`) — it
  cannot run forever.
- **Human checkpoints:** confirm the artifact + reviewer + `MAX_ROUNDS` before an
  unattended run; surface the final report for a human decision. Do not
  auto-submit anywhere.
- **Out of scope by design:** this skill does not run GPU experiments, push
  commits, or take destructive actions. Running new experiments is a manual,
  explicitly approved step outside the loop; if the project keeps run records
  and a committed budget, that run goes through them like any other.

## Anti-sycophancy

If the reviewer starts rubber-stamping across rounds — findings vanish while the
weakness behind them is still there — switch to a **fresh reviewer thread each
round** (no prior fix summaries, artifact only) so it can't be led. See the
protocol reference for the exact toggle.
