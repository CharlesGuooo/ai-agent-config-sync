# Blind adversarial review (Pass 2)

> Adapted from `skills/nature-reviewer` in github.com/Yuan1z0825/nature-skills (Apache-2.0):
> `references/reviewer-workflow.md` and `references/technical-concern-taxonomy.md`. Changed for a
> self-review of an AI paper: three emphasis briefs replace the five Nature axes; the originality
> and interdisciplinary-readership axes, the per-reviewer "overall assessment" and
> "recommendation posture", the domain gates and the punctuation rule were removed; severity uses
> CRITICAL / MAJOR / MINOR.

Why this shape: three reviewers drafted in one context are one reviewer with three hats. They
share every blind spot, and the second and third echo the first. Independence is what makes an
agreement between them evidence.

## 1. Build one immutable packet

Every reviewer receives exactly the same packet:

- the draft, with stable anchors (section, figure, table, equation, page or line);
- the list of figures, tables and supplements actually supplied, and what is missing;
- the assessment boundary (what this review can and cannot see);
- the venue's reviewer guidelines, when the venue is known;
- the common report skeleton below.

Never put into the packet: suspected concerns, your own reading of the claims, another report, a
draft synthesis, or targets for overlap.

## 2. Fix the emphasis briefs before anyone reads

| Reviewer | Leans on | Still covers |
|---|---|---|
| R1 | Soundness: baselines and their tuning, ablations, confounds, statistics, compute matching | everything, briefly |
| R2 | Positioning: the nearest prior work, the real delta, overclaims, "first" and "novel" | everything, briefly |
| R3 | Clarity and reproducibility: is the contribution legible by page 1, could it be rerun, are limitations stated | everything, briefly |

A brief is a lens, not a persona. Do not invent reviewer identities, specialties or seniority.

## 3. Run each reviewer in isolation

Launch each reviewer in its own context: a separate subagent, process or invocation that sees only
the packet and its own brief. When the environment cannot isolate contexts, run one reviewer per
invocation, or write plainly in the report that mutual blindness was not guaranteed.

Each reviewer builds a private concern ledger and emits:

```yaml
id: R1-M2                 # reviewer, severity initial, number
severity: MAJOR           # CRITICAL | MAJOR | MINOR
blocking: no              # MAJOR only: yes when the central claim cannot stand until resolved; CRITICAL is always blocking
claim_pointer: "…quoted sentence from the draft…"
evidence_pointer: Table 2; Section 4.3     # or "location not provided"
concern: Why the visible evidence does not yet support the claim.
resolution_test: The analysis, evidence or claim change that would close it.
```

Rules for the ledger:

- Emit a concern only when the draft supports it. `not assessable from the supplied material` is a
  boundary, not a flaw.
- No quotas. If a severity tier has nothing grounded, write `None identified from the supplied
  material`.
- Severity follows impact on the paper's case, not how hard the fix is or how sharp the wording
  sounds. A misleading error bar, denominator or test can be CRITICAL; a missing detail is MAJOR
  only when it prevents evaluating or reproducing a central result.
- No overall assessment, no rating, no accept/reject posture.

## 4. Freeze, then compare

Freeze every report before reading any of them side by side. Do not edit a frozen report to add,
remove or soften a concern after comparison, and do not redistribute concerns to look balanced.

In a separate synthesis pass:

- map equivalent concerns across reports to shared keys, after freezing and not before;
- label a concern **consensus** only when two or more reports raised it independently;
- keep consequential single-reviewer concerns, labelled as such;
- report genuine differences in emphasis as differences, not averaged away;
- keep the numbers audit (Pass 5) separate: an audit finding is never called reviewer consensus.

## 5. Hand-off to the synthesis

Pass the consensus concerns, the single-reviewer concerns and the boundary notes to the
synthesis in `SKILL.md`. Each keeps its quote, location, severity and resolution test.
