---
name: paper-writing
description: >-
  Decides what a paper's prose should say, then writes it — argument first, sentences second.
  Builds or rebuilds the abstract, introduction, related work, method, results, discussion,
  conclusion and title from your results, figures, notes or Chinese lab notes, for method,
  benchmark, systems, analysis and position papers. Writes beneath CLAIMS-LICENCE.md when the
  project has one. Use for "帮我写引言", "重写 related work", "这段读不通", "把我的中文笔记写成英文初稿",
  "write my abstract", "restructure the introduction", "does this section flow". Never invents
  results, mechanisms or references: a missing input becomes a placeholder or a question. Distinct
  from latex-paper-en (edits the .tex file), academic-humanizer (de-AIs a finished draft) and
  paper-stress-test (attacks a draft).
allowed-tools: Read, Write, Edit, Glob, Grep
license: MIT
compatibility: "offline — no scripts, no network, no credentials"
metadata:
  category: academic-writing
  tags: [writing, manuscript, argument, reverse-outline, chinese-to-english, claims-licence]
  source: >-
    Body and the original reference and example files vendored from
    github.com/Galaxy-Dawn/claude-scholar skills/nature-writing (MIT, (c) 2026 Gaorui Zhang), whose
    method is traceable to Prof. Peng Sida's public research-writing notes
    (pengsida/learning_research); renamed from nature-writing, upstream README.md and
    the upstream paper-review reference dropped (paper-stress-test owns review here), narrative-flow
    merged into the paragraph-flow reference. Added here: the licence rules and evidence ladder in this
    file; references/systems-paper.md adapted from Orchestra-Research/AI-Research-SKILLs
    20-ml-paper-writing/systems-paper-writing (MIT); parts of references/experiments.md and
    references/conclusion.md adapted from Yuan1z0825/nature-skills skills/nature-shared/core
    (Apache-2.0, modified); references/benchmark-paper.md, the running-example and alignment
    sections of references/introduction.md and the citation-level rules here re-express methods
    from HKUSTDial/Supervisor-Skills (paper-writer, intro-drafter, benchmark-paper-template) in our
    own words, with no text taken; references/position-paper.md and references/interpretability-claims.md
    written here.
---
# Paper Writing

Use this skill when the user needs help creating or rebuilding manuscript prose,
not merely polishing existing sentences.

## Core stance

- Author evidence comes first. Do not invent results, mechanisms, references,
  methods, novelty, sample sizes, statistics or limitations.
- Write the argument before writing the sentences.
- Make the paper easy to judge: relevance, contribution, trust, reuse and meaning.
- Claims are bounded by the evidence, and by the claims licence when the project has one.
- If essential evidence is missing, write a placeholder or ask for the missing
  input instead of filling the gap.

## Write beneath the licence

Before drafting any sentence that states a result, a cause or a contribution:

1. **Read the ceiling.** Look for the claims licence, CLAIMS-LICENCE.md (written by
   `claim-calibration` in `~/research-project/gates/`), normally at the project root, and read
   all of it. If the project records an approved one-sentence thesis (for example a `Thesis:`
   line in the licence brief), read that too.
2. **Draft only licensed restatements.** Every claim in the draft is one of the licence's
   licensed restatements, or a weaker or narrower wording of one. Where the licence records an
   author override, the overridden wording is the author's decision: use it as recorded.
3. **A removed clause is deleted, never hedged.** For a row graded `M: asserted`, the mechanism
   clause does not return as "may", "likely", "suggests", "is consistent with", "probably owing
   to" or "we speculate that". It may appear only as a plainly untested question naming the test
   that would settle it ("we did not test where the gain comes from; a budget-matched ablation
   would"), never as the explanation of a result. A retired or blocking claim does not appear.
4. **The contribution count follows the licence.** One contribution per licensed claim the paper
   leads with, or fewer when two merge. Nothing fixes the number; never add a contribution to
   fill a template slot or to replace a retired one.
5. **An `OPEN` licence licenses nothing yet.** If its decision lines are still open, draft
   structure and non-claim prose, leave each claim as a placeholder, and tell the author the
   licence is waiting for their decision. Do not choose for them.
6. **No licence in the project.** Draft results claims from the evidence with the claim-evidence
   map (see Output format), leave out any mechanism clause that no measurement supports, and
   recommend running `claim-calibration` before the abstract and contributions are final.

An approved thesis is the spine of the abstract, the last paragraph of the introduction and the
conclusion. Restate it; never raise it.

## What a source can support

Cite at the level of what you actually hold.

- **The full text, or the data, logs and result files.** State what they show, and nothing they
  do not.
- **Only an abstract.** Say what the work set out to do and its headline finding. Its numbers,
  its procedure and its implementation stay out of the draft until you have read further.
- **Only a bibliographic record** (title, authors, venue, year). Say that X et al. worked on Y.
  How they did it, and how well, needs more than the record.
- **Field common knowledge.** It goes uncited only when the sentence carries no number, no name
  and no comparison, and the argument would survive deleting it. If you are unsure, find a source.
- **What you recall about a paper** is not a source. Look it up or leave it out.

Related Work and Introduction are where this bites: write each citing sentence at the level of
the source behind it. Verify citations before delivery with the citation-verification guide in
`latex-paper-en`; `bibtex-manager` in `~/research-project/literature/` checks entries against
their records.

## Choose the genre

| Paper type | Open |
|---|---|
| Method or technique | [references/introduction.md](references/introduction.md), [references/method.md](references/method.md), [references/experiments.md](references/experiments.md) |
| Benchmark, dataset or evaluation | [references/benchmark-paper.md](references/benchmark-paper.md) |
| Systems (training or serving infrastructure, efficiency) | [references/systems-paper.md](references/systems-paper.md) |
| Empirical analysis or interpretability | [references/interpretability-claims.md](references/interpretability-claims.md) |
| Position | [references/position-paper.md](references/position-paper.md) |
| Theory | State each assumption next to its theorem; the theorems are the claims |

Venue rules (page limits, tracks, checklists) belong to `venue-templates` in
`~/research-project/manuscript/`.

## When to open extra files

| File | Open when |
|---|---|
| [references/article-architecture.md](references/article-architecture.md) | You need section-level structure, argument order, or published-article writing patterns |
| [references/abstract.md](references/abstract.md) | Drafting or revising an abstract, especially challenge-contribution and challenge-insight-contribution forms |
| [references/introduction.md](references/introduction.md) | Drafting or revising an Introduction: task framing, technical challenge, running example, alignment checks, contribution framing, or teaser/pipeline logic |
| [references/related-work.md](references/related-work.md) | Rebuilding Related Work as topic synthesis instead of a paper-by-paper list |
| [references/method.md](references/method.md) | Writing Method sections, pipeline modules, module motivation, technical advantages, or implementation details |
| [references/experiments.md](references/experiments.md) | Planning or writing Experiments/Results: evidence chains, baselines, ablations, main text versus appendix, tables |
| [references/conclusion.md](references/conclusion.md) | Writing a Discussion or Conclusion: modality, limitations as claim boundaries, future work |
| [references/paragraph-flow.md](references/paragraph-flow.md) | User asks whether a paragraph flows, makes sense, or is clear; use reverse outlining and paragraph-message checks |
| `paper-stress-test` in `~/research-project/review/` | Final manuscript self-review, rejection-risk audit, claim-evidence alignment, or reviewer-facing critique — that skill owns this, so it is not duplicated here |
| [references/chinese-author-workflow.md](references/chinese-author-workflow.md) | The user's notes are Chinese, mixed Chinese-English, or organized as lab notes rather than manuscript prose |
| [references/examples/index.md](references/examples/index.md) | You need concrete abstract, introduction, or method examples after choosing the relevant guide |

## Intake

Before drafting, identify:

- manuscript section: title, abstract, introduction, results, discussion,
  conclusion, significance paragraph or full outline
- paper type: method, benchmark or dataset, systems, empirical analysis or
  interpretability, position, or theory
- core claim: what the paper actually demonstrates, as the licence words it
- evidence: figures, measurements, comparisons, datasets, statistics or examples
- boundary: where the claim stops
- target venue or page limit, if provided

If any of `core claim`, `evidence` or `boundary` is absent, expose the gap before
drafting. You may still produce a scaffold with explicit placeholders.

## Writing workflow

1. Build a one-sentence argument: `In [system/problem], we show [advance] using
   [approach], supported by [evidence], with [boundary].` With an approved thesis, use it.
2. Choose the section architecture from `references/article-architecture.md` and the genre file.
3. Map each paragraph to one job: context, gap, approach, result, comparison,
   mechanism, implication or limitation.
4. Draft from evidence outward. Keep claims near the data that support them.
5. Calibrate verbs: `show`, `demonstrate`, `suggest`, `indicate`, `enable`,
   `may`, `could`, at or below the licence's wording. Calibration never brings back a clause
   the licence removed.
6. Remove unsupported novelty and universal claims. "First", "novel" or "not studied before"
   needs a documented search boundary: write "not located within the documented search
   boundary" and name the nearest prior work.
7. Run a paragraph-flow check: one paragraph, one message, with a clear first
   sentence and explicit sentence-to-sentence relation.
8. Return prose plus concise notes on assumptions and missing inputs.

## Section defaults

### Abstract

Default pattern:

`context/problem -> gap -> approach -> key result -> implication -> boundary`

For technical AI, ML, CV or method-heavy manuscripts, open
`references/abstract.md` and choose one of:

- `challenge -> contribution`
- `challenge -> insight -> contribution`
- `multiple contributions`

Keep it compact. Include quantitative or comparative detail when the user
provided it. End with what the work enables, not generic importance.

### Introduction

Use:

`field scale -> bottleneck -> prior attempts -> unresolved gap -> present study`

For method-heavy papers, open `references/introduction.md` and reason backward
from the technical challenge and contribution before drafting forward.

Do not summarize all results. The final paragraph should state what this paper
does and how it addresses the gap.

### Results narrative

Use an evidence ladder:

`system/workflow -> validation -> main result -> baseline comparison ->
diagnostic analysis -> application or generalization`

Each subsection should have a claim-first opening and then data support. A mechanism enters
only when a measurement supports it (graded `measured` where the project has a licence).

For ML/conference-style experiment sections, open `references/experiments.md`
and make sure each major claim is backed by comparison, ablation, or stress-test
evidence.

### Related Work

Use:

`topic scope -> representative methods -> limitation tied to this paper ->
distinction`

Group prior work by technical topic and mechanism, not by publication year.

### Discussion

Use:

`central advance -> evidence meaning -> relation to prior work -> constraints ->
future use`

This is where interpretation and limitations belong. Do not repeat the Results
section figure by figure. Open `references/conclusion.md` for modality and limitations.

### Conclusion

Use:

`contribution -> decisive evidence -> implication -> boundary`

No new data. No unsupported promises.

### Title

Prefer concrete titles that combine:

`system/object + action/capability + application or consequence`

Avoid slogan titles, grant-style aims and overbroad field claims.

## Output format

Default output:

1. `Draft:` with the requested prose.
2. `Section outline:` with `3-7` compact bullets when the task involves a full section.
3. `Assumptions or missing inputs:` with only material issues.
4. `Claim-evidence map:` for major claims, using `Claim: ... | Evidence: ... | Licence: <row, or none> | Status: supported/needs evidence`.
5. `Why this structure:` with `2-4` short bullets.

For Chinese author notes, provide polished English first, then brief Chinese
notes explaining major structural choices.
