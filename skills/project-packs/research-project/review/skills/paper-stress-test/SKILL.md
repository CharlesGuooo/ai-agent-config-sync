---
name: paper-stress-test
compatibility: "offline — no scripts, no network, no credentials"
description: >-
  Adversarially stress-tests YOUR OWN draft before submission, as the harshest fair reviewer
  would, and returns findings, never a score or verdict. Passes: claim audit with attribution
  ablations, blind reviews from isolated reviewers, AI-venue norms, a licence audit against
  CLAIMS-LICENCE.md, and a forensic audit of every number; ends with outcome, mechanism and
  honesty per claim. Use for "stress-test my paper", "投稿前帮我挑毛病", "模拟审稿", "what would
  a harsh reviewer say", "find the holes before submission", "is every claim supported", "red-team
  my paper". Not for someone else's paper (peer-review), setting the claim ceiling
  (claim-calibration), or a cross-model loop (auto-review-loop).
allowed-tools: Read, Write, Edit, Glob, Grep
metadata:
  category: research
  tags: [adversarial, claim-audit, pre-submission, blind-review, numbers-audit]
  source: >-
    Written in this repo. Pass 2's blind-review protocol and Pass 5's numbers audit are adapted
    from github.com/Yuan1z0825/nature-skills skills/nature-reviewer (Apache-2.0, references/
    reviewer-workflow.md, technical-concern-taxonomy.md, forensic-consistency-audit.md); the
    Nature review axes, the originality axis, the recommendation posture and the punctuation
    rule were left out. See references/blind-review.md and references/numbers-audit.md.
---

# Paper Stress Test (adversarial self-review)

Goal: surface every rejection reason *before* a reviewer does, so you can fix it. Work from the
actual draft (`.tex`/`.pdf`/`.md`). The output is findings and per-claim grades. **It is never a
score, a rating or an accept/reject verdict**: whether and where to submit is the author's call.

## Ground rules for every finding

- **Quote it.** Every finding quotes the draft (a sentence, a caption, a table cell) and gives its
  location. A finding you cannot anchor to quoted text is not reported. Never quote text that is
  not in the draft, and never paraphrase a quote into something stronger.
- **Grade severity honestly, in both directions.**
  - `CRITICAL`: a careful reviewer would reject on it, or the central claim cannot stand until it
    is fixed.
  - `MAJOR`: likely to appear in a first-round review; it weakens a claim without sinking the
    paper.
  - `MINOR`: local polish.

  A list of twenty nits that misses the one fatal flaw is worse than useless: the author submits
  believing the paper is safe. Calling a matter of taste CRITICAL costs them a week for nothing.
  Both are failures.
- **Make it actionable.** Every CRITICAL and MAJOR finding carries a concrete fix ("add the
  budget-matched baseline to Table 2", not "strengthen the evaluation") and a resolution test:
  the evidence, analysis or edit that would close it.

## Pass 1 — Claim audit (is every claim earned?)

> **This pass asks whether evidence exists.** It does not ask whether the evidence supports the
> *mechanism* the sentence asserts — a claim can be `Supported` here and still attribute the
> result to a cause nobody measured. If the paper makes causal claims, run `claim-calibration`
> in `~/research-project/gates/` first: it grades outcome, mechanism and honesty separately and
> sets the wording ceiling that Pass 4 then audits against.

Extract each **substantive claim** (contributions, "we show/prove/achieve", SOTA assertions,
generalization claims, efficiency claims). For each, classify the support:

- **Supported** — backed by an experiment (which table/figure?), a proof, or a citation.
- **Under-supported** — partial evidence, narrow setting, or a single seed/dataset.
- **Unsupported / overclaim** — no evidence, or the evidence doesn't match the claim's scope
  (e.g. "robust in the wild" from one clean benchmark; "real-time" without latency numbers on
  the stated hardware).

Output a table: `claim | quoted location | support type | evidence ref | finding`.

**Attribution check.** For the headline gain, ask whether any ablation isolates the core
mechanism from everything that changed alongside it: a stronger base model or encoder, extra
data, a larger compute or inference budget, a routing or post-processing step, prompt changes, or
favourable test samples. If none does, report `MAJOR — gain not attributed to the mechanism`, and
name the accompanying change that could produce the same number.

## Pass 2 — Blind adversarial review (write the rejection)

Write the strongest *honest* case against the paper, from reviewers who have not seen each
other's work. The protocol is in [references/blind-review.md](references/blind-review.md):

1. One immutable packet: the draft, its figures and tables, the assessment boundary, and the
   venue's reviewer guidelines if known. No suspected concerns go into the packet.
2. Three emphasis briefs fixed before anyone reads: **soundness** (baselines, ablations,
   confounds, statistics), **positioning** (the nearest prior work and the real delta), and
   **clarity and reproducibility**.
3. Each reviewer runs in an isolated context — a separate subagent or invocation. If isolation
   is impossible, say so in the report; never present shared-context drafting as independent.
4. Each report is frozen before any comparison. A concern is **consensus** only when two or more
   reviewers raised it independently; a consequential single-reviewer concern is kept, not
   dropped.

Cover, across the three: the one-sentence reason a reviewer would reject; missing baselines and
unfair comparisons (tuned-yours vs default-theirs, a stale or weak baseline, unmatched inference
compute); confounds and ablations not run; hidden assumptions and failure modes the paper avoids
showing; and "delta too small": which prior work makes this incremental. For each attack, give
the **cheapest credible defense** (an ablation, a citation, a scoped claim).

If `CLAIMS-LICENCE.md` records an author override, check in the synthesis whether any reviewer
attacked it. If none did, add it as a known attack surface with the rival mechanism the licence
names.

## Pass 3 — AI-venue norms (NeurIPS/ICML/ICLR/CVPR/ACL reviewer guidelines)

Assess each area as findings, with no score attached:

- **Soundness** — are the claims supported by correct, adequate experiments or theory?
- **Positioning** — for each contribution, name the nearest prior work and the axis on which this
  paper differs. If the session can search the literature (`paper-lookup`, or another scholarly
  search), search two or three keyword groups from the method and the problem setting, record the
  search boundary (sources, queries, date), and report a close work the draft does not cite as
  `MAJOR — nearest work missing`. A search result tells you that a paper exists and what it is
  called, not what its numbers are or how its method works: use only the metadata (title,
  authors, venue, year) unless you read the paper itself. The defensible wording is "not
  located within the documented search boundary; nearest work: X". Flag "first", "novel" and
  "has not been studied" in the draft as findings. With no search capability, say so and stop at
  the works the draft already cites.
- **Reproducibility** — could a reviewer rerun this? Code, configs, seeds, hardware, data access;
  cross-check with `repro-pack`.
- **Clarity** — is the contribution legible by the end of page 1? Does each listed contribution
  map onto a method section and an experiment? Does the running example of the introduction
  reappear in Figure 1, the method and the case study?
- **Limitations and ethics** — are limitations stated honestly (reviewers expect them), and are
  there broader-impact or ethics gaps?

## Pass 4 — Licence audit (does the draft stay under the ceiling?)

Run this when the project has a claims licence (`CLAIMS-LICENCE.md`, written by
`claim-calibration`). Check every claim sentence in the abstract, introduction, contribution
list, figure captions and conclusion:

| Finding | Severity |
|---|---|
| The sentence matches no licence row | `MAJOR`; `CRITICAL` in the abstract or contribution list |
| Its scope, verb or generality exceeds the licensed restatement | `CRITICAL` in the abstract or contribution list, `MAJOR` elsewhere |
| It keeps a mechanism clause the licence grades `M: asserted`, or one the licence removed | `CRITICAL`. The fix is deletion or the discriminating ablation, never a softer verb |
| A headline number differs from the licence's number-to-disk entry | `CRITICAL` |
| A claim the licence retired or marked BLOCKING is still in the draft | `CRITICAL` |

Output: `quoted sentence | location | licence row | licensed wording | gap | severity`. A
recorded author override is not a finding here; Pass 2 handles it.

With no licence on disk, say so in one line and skip this pass. Do not invent a ceiling.

## Pass 5 — Numbers audit (does every number agree with every other?)

After the Pass 2 reports are frozen, audit the numbers as a separate pass:
arithmetic and identities, metric bounds, prose against tables and figures, the unit of analysis
(seed, evaluation item, macro or micro), provenance and leakage, dispersion anomalies, and the
reproducibility gate. Method, statuses and the finding record are in
[references/numbers-audit.md](references/numbers-audit.md). Keep these findings apart from reviewer
consensus, and never call a suspicious number a confirmed error without arithmetic proof or the
source data.

## Synthesis

1. **Per-claim grades**, in the vocabulary `claim-calibration` uses. If `CLAIMS-LICENCE.md` exists,
   start from its grades and change one only where the draft diverges; otherwise grade here.

   | ID | Claim (abridged, quoted location) | O | M (rival) | H | Findings |
   |---|---|---|---|---|---|
   | C1 | … | `unsupported` / `observed` / `supported` / `strong` | `measured` / `asserted` / `none` | `bounded §x` / `unbounded` | F3, F7 |

   The three axes stay separate. Never average them or fold them into one grade.
2. **Fix list**, ordered `CRITICAL` → `MAJOR` → `MINOR`: finding, quoted location, fix,
   resolution test, rough effort. Lead with the single finding most likely to sink the paper.
3. **Boundary**: what this review could not assess (missing supplement, no search capability,
   no licence on disk, no isolation for blind review).

End there. No verdict line, no score, no "ready / not ready": the author decides.

## Notes

- Cross-checks: run `bibtex-manager` on cited works the claims lean on (do they say what the
  draft says?) and `repro-pack` on the reproducibility claim.
- Stay fair: the point is to harden a real contribution, not to nuke good work. Separate
  "fatal" from "a reviewer might grumble".
