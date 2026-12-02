---
name: idea-forge
description: >-
  Turns a field's anomaly register into 3-8 candidate research ideas. Every candidate is traceable
  to a named anomaly and written in the exact form idea-triage consumes. Use after field-map, or
  whenever you have a pile of unresolved observations and need candidates: "从这些矛盾点里想几个方向",
  "能做什么", "给我几个候选", "what could I actually do with this", "turn these into ideas".
  Refuses two things on purpose — a candidate that cannot be traced to a specific anomaly, and a
  pool where every candidate is "combine A and B", which is the shape a model produces when it has
  nothing. Generates wide and does not select; selection is idea-triage's job and it belongs to a
  human. Distinct from hypothesis-generation, which starts from an experimental observation you
  already have rather than from the literature.
allowed-tools: Read, Write, Edit, Grep, Glob, AskUserQuestion
compatibility: "reads the field map on disk; no credentials. The optional failure probe runs a model, inference only, on the human's probe allowance in the research environment"
metadata:
  category: research
  tags: [ideation, candidates, anomalies, divergence]
  source: >-
    Written in this repo. Four lenses and the timing window adapt text from
    Orchestra-Research/AI-Research-SKILLs (MIT, (c) 2025 Claude AI Research Skills Contributors):
    tension triage and the simplicity test from 21-research-ideation/brainstorming-research-ideas
    (frameworks 3 and 7); hidden-constraint triage, the jargon strip and the timing window from
    21-research-ideation/creative-thinking-for-research (frameworks 4, 3 and 7); the failure
    probe's boundary types and self-check from brainstorming-research-ideas framework 6. Their
    converge and ranking phases were not taken.
---

# Idea forge

Input: `ANOMALIES.md` and `FIELD-MAP.md` from `field-map`, and `ideas/PROBE-<date>.md` when a
failure probe ran.
Output: 3-8 candidates in `idea-triage`'s step-1 format, nothing else.

State handling: [../idea-triage/references/state-contract.md](../idea-triage/references/state-contract.md).

**This skill diverges. It does not choose.** Generating wide with a machine and selecting with a
person is the arrangement the evidence supports: LLM ideas were judged *more novel* than expert
ideas in blind review, and human re-ranking of them improves feasibility — but their scores
collapse further than human ideas once executed. Generation is where the machine helps. Selection
is `idea-triage`, and there is a human in it.

## Procedure

### 0. Run the failure probe, if the human allowed one

When `STATE.md` has a `PROBE` line (a live `probe` decision), run the current best model on the
task, inference only, and write where it fails to `ideas/PROBE-<date>.md`:
[references/failure-probe.md](references/failure-probe.md). With no `PROBE` line, skip this step and
write "no failure probe ran" in the pool's header.

**Done when:** `PROBE-<date>.md` exists with receipted runs behind every count, or the header says
no probe ran.

### 1. Read the anomalies. Do not read the priors yet.

Load `ANOMALIES.md`, and `PROBE-<date>.md` if step 0 wrote one: each `P` row is worked from here on
like an anomaly, usually as pattern 3 (the benchmark's implicit assumption is where the model
breaks) or 4 (the field's number hides the failure). Do **not** open the Priors section of
`FIELD-MAP.md` until step 5 — it exists to be compared against, and reading it now makes the
comparison worthless.

**Done when:** every anomaly is listed with its pattern number and source papers, and every probe
row with its pattern number and run.

### 2. Work each anomaly with the lens its pattern deserves

One pass per anomaly. The pattern number chooses the lens; do not apply every lens to everything.

| Pattern | Lens | The move |
|---|---|---|
| **1 contradiction** | Tension triage | Ask: **is this trade-off fundamental, or an artifact of current methods?** If artifact, the reconciliation is the contribution. If fundamental, characterising the frontier is the contribution. Either answer is a paper — this lens cannot dead-end |
| **2 explanation gap** | Mechanism isolation | What measurement would distinguish the folk explanation from the next most likely one? The measurement is the paper |
| **3 scope mismatch** | Boundary probe | Name the implicit assumption in the evaluation, violate it deliberately, and ask whether the failure is fundamental or fixable |
| **4 evidence gap** | Instrument-first | If the field asserts something it cannot measure, building the measurement is the contribution — and it is usually more citable than another method |
| **5 assumption challenge** | Hidden-constraint triage | List the stack's constraints and classify each **Hard** (logically necessary) / **Soft** (convention) / **Hidden** (not stated, assumed by everyone). Then relax or replace a Soft or Hidden one. **Exposing and dropping a hidden constraint is the most reliable route from incremental to transformational** |
| any | Strip the jargon | Restate the problem with no domain terms — "a system that must selectively aggregate from a large set where relevance is context-dependent and cost is quadratic" rather than "improve attention efficiency". Then ask who else has that problem. Analogies transfer at the level of mechanism or not at all |
| any whose rigor appraisal flags baseline fairness or Low rigor | Simplicity test | Strip the leading method to its one key idea, build that minimal version with care, and compare at the same compute budget and the same tuning effort. If the gap is small, the simplicity is the contribution ("a simple X with one change matches Y"); if it is large, you now know what the complexity buys ("component Z, not the rest, drives Y") |

**Done when:** every anomaly has produced at least one raw candidate, or a written reason it
produced none. *Open field on the generating, narrow bridge on the coverage.*

### 3. Check the timing window

For each raw candidate ask: **what changed that makes this feasible now?**

- Requires something that does not exist yet → park it, say so.
- Could have been done five years ago → someone probably did. Go and check before proposing it.
- **Became feasible in roughly the last 6-18 months** → that is the window.

This is the only concrete novelty heuristic in use here, and it is a question about the world
rather than a rating of the idea. It also predicts scoop risk directly: a candidate that opened up
eighteen months ago has competitors.

Then ask the question that is specific to AI: **would the next base-model release, or plain scale,
close this anyway?** If so, the window is closing rather than opening, because the candidate is
racing the scaling curve. Do not drop it here. Write `scale-exposed` in its Enabler cell, so
`idea-triage` pairs it against its standing base-model rival.

**Done when:** every surviving candidate names the enabler and when it landed, and every candidate
that scale alone would close is marked `scale-exposed`.

### 4. Apply the two refusals

**Refusal 1 — no untraceable candidates.** Every candidate cites the anomaly ID it came from, or
the probe row and its run (`P2 (R01)`). A
candidate you cannot trace is a candidate you invented from the prior distribution, and that is
exactly the failure mode this skill exists to avoid. **Drop it. Do not backfill a justification.**

**Refusal 2 — refuse a combination-shaped pool.** If every surviving candidate is of the form
"apply A to B" or "combine A and B", **stop and report the refusal instead of emitting the pool.**

LLM ideas are "disproportionately concentrated around bridge-like opportunities and synthesis
methods", with a range narrower than and systematically shifted from human research taste
([2607.01233](https://arxiv.org/abs/2607.01233)). An automated system classified *micro-batching
for SGD* — 2018 — as novel because a keyword search returned nothing
([2502.14297](https://arxiv.org/html/2502.14297v2)). A pool that is all combinations means the
anomaly register was too thin to work from, not that the field is full of combinations waiting to
be made.

Recovery: go back to `field-map` and look harder at pattern 5. Assumption challenges are what the
register is usually missing when this fires.

**Done when:** every candidate has an anomaly ID, and at least one candidate is not
combination-shaped.

### 5. Now open the priors, and diff

Read `FIELD-MAP.md` § Priors — the beliefs recorded before any searching.

For each candidate, mark one:

- **CONFIRMS** a prior — you already thought this. Fine, but it is not what reading bought you.
- **CONTRADICTS** a prior — the literature says something you believed is wrong. **These are the
  valuable ones.** Flag them.
- **NEITHER** — you had no view. Also valuable; it is genuinely new ground.

**A pool that is entirely CONFIRMS means the reading did not do any work**, and the run should say
so out loud rather than presenting an anchored pool as a discovery.

**Done when:** every candidate carries one of the three marks, and the balance is stated.

### 6. Write the pool in idea-triage's format

Exactly the shape its step 1 expects — `ID`, a claim as **"X causes/enables Y in setting Z"**, and
a provenance line. No scores. No ranking. No recommendation.

Each candidate also names its **nearest prior work and the axis that differs**: the closest paper
in the field map's corpus, and the one dimension on which the candidate departs from it — what is
acted on, the mechanism, the granularity of the input, or the problem setting. A shared title or
keyword settles nothing either way. When no dimension separates the two, the candidate is that
paper: drop it, and say so under "Not emitted". When the field map located nothing close, write
"not located within the field map's search boundary" and name the nearest adjacent work it did
locate. This column is how novelty is stated here, as a named neighbour and a named difference,
never a rating.

**3-8 candidates.** Below three, the anomaly register was too thin — go back. Above eight,
`idea-triage` caps at six for the tournament anyway, so cut the weakest yourself and say which.

**Done when:** the file can be handed to `idea-triage` with no reformatting, every candidate names
its nearest prior work and the axis that differs, and no numeric score appears anywhere.

## The artifact

`ideas/CANDIDATES-<date>.md`, in the **project**, not the field directory — a field map is shared
across papers, a candidate pool belongs to one decision.

```markdown
# Candidates — continual learning for VLMs — 2026-08-20
From ANOMALIES.md (11 anomalies) · no failure probe ran · field map: fields/cl-vlm/

| ID | Claim | From | Enabler | Nearest prior work · axis | vs priors |
|----|-------|------|---------|---------------------------|-----------|
| I1 | Evaluating domain-incrementally rather than task-incrementally reverses the reported ranking of PEFT and replay methods on VLM continual learning | **A7** (pattern 5) | nothing new needed — the assumption was never tested | Wu'25 (names the setting, does not evaluate it) · problem setting | **CONTRADICTS** prior (2) |
| I2 | The frozen-backbone gain comes from feature reuse, not from reduced interference, in low-data regimes | **A9** (pattern 2) | cheap probing at scale, ~12 months | the six A9 papers (report the gain, measure no cause) · mechanism | NEITHER |
| I3 | Compute-matched replay closes the gap that motivates most PEFT continual-learning work | **A3** (pattern 1) | — | Zhang'26 (tunes replay, at an 8× smaller budget) · problem setting | **CONTRADICTS** prior (1) |

## Balance
3 candidates · 2 CONTRADICT a prior, 1 NEITHER, 0 CONFIRMS.
Reading did real work.

## Not emitted
Two raw candidates were combination-shaped ("apply LoRA-style routing to replay buffers") and
were dropped under refusal 2 rather than padding the pool.
```

## What this skill will get wrong if you let it

**It will drift toward the recommendation.** Every instinct says to end with "I'd suggest I1."
Do not. `idea-triage`'s whole design — pairwise only, no absolute scores anywhere, a forced kill —
exists because a ranked list is the shape that never actually kills anything. Handing it a
pre-ranked pool defeats it before it starts.

## Standalone behaviour

| | |
|---|---|
| **Wants from state** | `ideas[]` for prior kills — a candidate matching a killed idea should be flagged, not silently re-proposed |
| **Fallback** | Glob `ideas/TRIAGE-*.md` for prior kill lists. Absent those, skip the check and say so |
| **Degrades without an environment** | Cross-project kill memory, and the failure probe, which needs the human's probe allowance and run receipts |
| **Does not degrade** | Everything else. The anomaly register on disk is the real input |
