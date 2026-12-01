---
name: rebuttal
description: >-
  Writes, audits or revises a point-by-point response to the reviewers of YOUR paper: reads the
  venue's current rules first, classifies each comment, decides what to concede and what to
  defend, and produces the replies plus the revision list that must match them. Use for "写
  rebuttal", "审稿意见回复", "逐点回复", "大修回复", "如何回复 reviewer", "reviewer 说我 novelty
  不够", "respond to reviewers", "draft the rebuttal", "reviewer 2 wants an experiment I cannot
  run". Covers NeurIPS/ICLR/ICML/CVPR/ACL rebuttal windows and journal revisions (TMLR, TPAMI,
  RA-L). Distinct from peer-review, which writes a review, and paper-stress-test, which predicts
  the attack before submission.
license: MIT and Apache-2.0 (see metadata.source)
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
compatibility: "offline — one stdlib Python script (scripts/check_package_consistency.py) for LaTeX revision packages; no network, no credentials"
version: 0.2.0
status: Beta
metadata:
  category: research
  tags: [rebuttal, reviewer-response, revision, openreview, peer-review]
  source: >-
    Three-way merge. Base and ours: github.com/Galaxy-Dawn/claude-scholar skills/nature-response
    (MIT, (c) 2026 Gaorui Zhang), itself the nature-skills skill of May 2026, when nature-skills
    was MIT. Theirs: github.com/Yuan1z0825/nature-skills skills/nature-response at 2bd443a
    (Apache-2.0 since 2026-06-18), which added the decision-type gate, reviewer visibility,
    per-item work status, the package-consistency audit with scripts/check_package_consistency.py
    and its test (now scripts/tests/check_package_consistency_tests.py), the LaTeX templates, and four test fixtures. Changed here: AI-venue source
    hierarchy, a read-the-current-call step and rules for runs made during the window
    (references/venue-mechanics.md), a conference-rebuttal decision type, shared-forum
    visibility, ML-venue concern types, and the Nature punctuation rule and nature-shared links
    removed. The broken "mined writing memory" pointer was dropped. tests/ kept: 10 scenarios plus
    a rubric; latex-paper-en/evals/ is the in-repo precedent for keeping one.
---

# Rebuttal: responding to reviewers

Turn reviews, a decision letter or forum thread, author notes and draft replies into an auditable
response: every reviewer concern understood, answered, and mapped to a concrete change, a
justified scientific reply, or an unresolved author action.

## Default stance

- **Read the venue's current rules before drafting** (`references/venue-mechanics.md`, step 0):
  length, revised PDF, new results, who sees what. Never carry last year's limits forward.
- Preserve each reviewer comment faithfully before responding.
- Answer every concern or mark it unresolved. Map every response to manuscript evidence, a
  revision location, a justified disagreement, or `AUTHOR_INPUT_NEEDED`.
- Keep the response action, the per-item work status and the package readiness separate: what
  should be done is not evidence that it was done.
- Do not invent experiments, analyses, citations, line numbers, figure panels, supplementary
  items, editor instructions, reviewer identities or manuscript changes.
- **Numbers come from files.** A result from a new run is quoted only from that run's output
  files; until then it reads `[TO VERIFY]`.
- **Stay under the claims licence.** If the project has one (`CLAIMS-LICENCE.md`, from
  `claim-calibration`), no reply claims more than it allows. Conceding a reviewer's point and
  narrowing a claim is always allowed; strengthening one is the author's decision.
- **Positioning replies name the nearest work.** Answer "not novel" with the nearest prior work
  and the concrete axis of difference; never with "first" or "nobody has done this".
- Prefer concise, evidence-linked replies over long defensive explanations. When disagreeing,
  acknowledge the concern first, then give a scientific or scope-based reason.
- When a reviewer missed something already in the paper, treat it as a presentation problem:
  answer directly, improve the passage, give the location. Never reply "as already stated".
- Treat responses as potentially public; many venues publish them.

## Visibility

Who may see each reply is set by the venue (`references/venue-mechanics.md`):

- **Mutually blind** (journals, and the default when the rules are unknown): one standalone
  response per reviewer, no cross-references between reviewers, and an internal master tracker
  labelled as not reviewer-facing. Repeated concerns get a complete answer in each file.
- **Shared forum** (typical OpenReview conferences): a general response plus one reply per
  review. Each central concern is still answered under its own review; no reviewer's rating or
  confidential remark reaches another; AC-only content stays in the AC-only channel.

## Workflow

1. **Venue and phase.** Read the current call and record its rules in the strategy summary. A
   conference rebuttal has decision type `conference-rebuttal`; a journal revision goes through
   the decision-type gate.
2. **Decision-type gate (journals).** Take Major or Minor Revision, revise-and-resubmit or
   transfer from the letter or the user's words. If a package-level strategy depends on it and it
   is unknown, ask once and pause only that work; never infer it from the number, tone or
   difficulty of the comments. Major Revision: an evidence-first work plan. Minor Revision: a
   bounded correction plan, without downgrading any comment that is genuinely major.
3. **Task mode.** `draft`, `audit`, `revise`, `triage-only`, `cover-letter`, `revision-package`,
   `latex-template` or `appeal-like` (`references/intake-and-routing.md`). A local wording edit
   or a bounded audit returns just that, not a full package.
4. **Split and label.** Editor instructions first (`E.1`), then reviewer items (`R1.1`, `R1.2`,
   `R2.1`; at OpenReview venues the review's own ID works). Split compound items.
5. **Classify** each item by category and severity (`references/comment-taxonomy.md`, including
   the ML-venue concern types), action label, work status, required input, expected output and
   blocking state (`references/action-mapping.md`).
6. **Strategy first.** Build the internal master strategy and tracker before writing prose.
   Surface conflicts between reviewers there, never in a reviewer-facing reply.
7. **Runs during the window.** A requested experiment is a run like any other: if the project keeps
   run records, record it before launching; if it has a committed budget, check what is left. A
   run that would exceed the budget, change the selected idea, or strengthen a claim beyond the
   licence goes to the human (`references/venue-mechanics.md`).
8. **Draft** the replies under the visibility model, mapping each claimed change to a location or
   a visible placeholder. When editing the manuscript, work on a copy and mark changes; pasted
   revised text is italic (`references/response-structure.md`, `references/latex-templates.md`).
9. **Mark status honestly.** `VERIFIED_DONE` only against an inspectable artifact;
   `REPORTED_DONE_UNVERIFIED` when the author says so without one.
10. **QA** with `references/qa-checklist.md`. When a revised manuscript ships with the response,
    also run `references/package-consistency-audit.md`; for LaTeX packages run
    `python scripts/check_package_consistency.py` (resolve the path relative to this skill)
    after every manuscript edit and before delivery.
11. **Readiness** from the item statuses: `ready_to_submit`, `draft_with_placeholders`,
    `needs_author_input` or `blocked`. Never `ready_to_submit` while a blocking, unverified or
    `TODO_*` item remains.

## Output format

Unless the user asks for another format, return:

```text
Response strategy summary (internal)
- Venue rules (read <date>): length, revised PDF, new results, visibility, AC channel
- Decision type:
- Task mode:
- Overall posture:
- Major risks:
- Package readiness:

Internal master tracker (not reviewer-facing)
| ID | Reviewer concern | Type | Severity | Proposed action | Work status | Required input | Expected output | Blocks finalization? |
|---|---|---|---|---|---|---|---|---|

Replies, per the visibility model
- [general response, if the venue allows one and the model is a shared forum]
- [one reply or file per reviewer]

Manuscript change checklist
- [specific manuscript changes or placeholders]

Missing information / risk flags
- [specific unresolved items or "None"]

中文核对
- [when the user writes in Chinese; otherwise omit unless useful]
```

## Red lines

- Do not ignore any reviewer comment, or rephrase one in a way that changes its meaning.
- Do not claim a revision or a run happened unless the user supplied it.
- Do not use hostile or accusatory language, or rebuke a reviewer for missing existing text.
- Do not cite time, money or convenience as the primary reason for not doing a requested
  experiment; give the scientific or scope reason, and narrow the claim.
- Do not hide limitations.
- Do not disclose one reviewer's comments, rating or confidential remarks to another.
- Do not ask reviewers to change their ratings unless the venue invites it.
- Do not draft an appeal as the default path; route appeal-like cases separately.

## Related files

| File | Open when |
|---|---|
| [references/venue-mechanics.md](references/venue-mechanics.md) | Always first: the current call, visibility models, runs during the window |
| [references/intake-and-routing.md](references/intake-and-routing.md) | Fixing venue, phase, decision type, task mode, minimum inputs and readiness |
| [references/source-basis.md](references/source-basis.md) | Source hierarchy and where each venue publishes its rules |
| [references/comment-taxonomy.md](references/comment-taxonomy.md) | Classifying comments, including the ML-venue concern types |
| [references/action-mapping.md](references/action-mapping.md) | Action labels, work status, tracker fields, blocking state |
| [references/response-structure.md](references/response-structure.md) | Forum replies, per-reviewer letters, cover letters, marked manuscripts |
| [references/tone-and-stance.md](references/tone-and-stance.md) | Wording, disagreement, a reviewer who missed existing text |
| [references/chinese-author-alignment.md](references/chinese-author-alignment.md) | The user writes in Chinese or supplies Chinese notes |
| [references/difficult-cases.md](references/difficult-cases.md) | Impossible experiments, conflicting or repeated requests, citations, statistics, compliance, transfer, appeal-like cases |
| [references/latex-templates.md](references/latex-templates.md) | LaTeX letters and marked manuscripts for a journal revision |
| [references/package-consistency-audit.md](references/package-consistency-audit.md) | A revised manuscript ships with the response |
| [references/qa-checklist.md](references/qa-checklist.md) | Before finalizing, or when auditing a draft |
