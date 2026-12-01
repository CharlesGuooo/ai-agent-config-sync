# Comment taxonomy

Use this file to classify reviewer comments before drafting responses.

## Severity

| Severity | Meaning | Default handling |
|---|---|---|
| `minor` | Presentation, clarity, formatting, citation, or small method-detail issue that does not alter the main evidence chain | Usually draftable with text change or citation placeholder |
| `major` | Evidence, validation, method, statistics, interpretation, or scope issue that may affect claims or editorial confidence | Requires explicit action, evidence, or author input |
| `blocking` | Ethics, compliance, data integrity, missing required approval, unsupported central claim, or unresolved fatal methodological issue | Do not draft a confident response without author action |
| `unclear` | Insufficient information to judge severity | Flag for author confirmation |

## Categories

### Editorial / presentation

Includes unclear writing, structure problems, missing definitions, figure readability, title/abstract mismatch, or confusing terminology.

Default strategy:

- Usually `ACCEPT_TEXT` or `ACCEPT_FIGURE`.
- Revise wording, structure, legend, definition, or abstract-title alignment.
- Give section, page, line, figure, or placeholder.

### Evidence / interpretation

Includes unsupported claims, overinterpretation, missing control, causal claim not justified, clinical relevance not shown, or alternative explanation.

Default strategy:

- Use `ACCEPT_EXPERIMENT`, `ACCEPT_ANALYSIS`, `SOFTEN_CLAIM`, `CLARIFY_EXISTING`, `PARTIAL`, or `DISAGREE`.
- Do not invent results.
- If evidence is absent, soften the claim and add a limitation.

### Methodological

Includes missing method detail, reproducibility issue, missing baseline, missing validation, unclear sample size, software/model/version not stated.

Default strategy:

- Use `ACCEPT_TEXT`, `ACCEPT_ANALYSIS`, or `AUTHOR_INPUT_NEEDED`.
- Request exact method details when author notes are vague.
- Map to Methods, Supplementary Methods, protocol, code, or figure/table.

### Statistical

Includes inappropriate test, missing effect size, multiple testing issue, insufficient power, missing confidence interval, unclear replicate definition.

Default strategy:

- Treat major statistical critiques as high risk until details are supplied.
- Ask for test name, replicate unit, sample size, correction method, effect size, confidence interval, and exact results where relevant.
- Do not invent p-values, confidence intervals, sample sizes, or effect sizes.

### Data / code / materials

Includes missing accession number, source data unavailable, code not provided, restricted data not justified, FAIR metadata incomplete, materials availability.

Default strategy:

- Use `ACCEPT_TEXT`, `CLARIFY_EXISTING`, `AUTHOR_INPUT_NEEDED`, or `BLOCKING`.
- Request repository, accession, DOI, license, access route, or restriction reason.
- Use `repro-pack` if the user asks for full code- and data-availability wording.

### Citation / positioning

Includes missing prior work, inaccurate novelty claim, wrong comparison, field context incomplete, reviewer-requested citation.

Default strategy:

- Use `ADD_CITATION`, `SOFTEN_CLAIM`, `CLARIFY_EXISTING`, or `DISAGREE`.
- Add citations only when genuinely relevant and verified.
- Do not fabricate DOI, publication year, title, journal, or authors.

### Scope / feasibility

Includes requested experiments beyond scope, future-work suggestions, journal-fit concerns, transfer-related concerns.

Default strategy:

- Use `PARTIAL`, `OUT_OF_SCOPE`, `SOFTEN_CLAIM`, or `DISAGREE`.
- Acknowledge scientific value.
- Give a study-design or scope reason, offer alternative evidence, and add a limitation.
- Avoid time, funding, or convenience as the primary reason.

### Ethics / compliance

Includes ethics approval missing, consent missing, animal/human-subject reporting, competing interests, image/data integrity, or permissions.

Default strategy:

- Usually `BLOCKING` or `AUTHOR_INPUT_NEEDED`.
- Request exact approval number, institution, consent statement, reporting checklist, image-processing details, or data-integrity explanation.
- Do not draft around missing required compliance.

## ML-venue concern types

Reviews at ML venues (OpenReview forums, ARR, CMT) arrive as numbered weaknesses and questions.
Classify each by what it actually asks for, then pick the action. The category and severity above
still apply; this layer decides the response approach.

| Type | What it is | Response that works | Usual actions |
|---|---|---|---|
| `misreading` | The reviewer's account of the method contradicts the paper | Answer the point directly, then make the passage harder to misread | `CLARIFY_EXISTING`, `ACCEPT_TEXT` |
| `missing-evidence` | Asks for an experiment, ablation, dataset or seed count the paper lacks | Run it if the venue allows new results and the budget covers it (`venue-mechanics.md`); otherwise narrow the claim | `ACCEPT_EXPERIMENT`, `ACCEPT_ANALYSIS`, `SOFTEN_CLAIM`, `PARTIAL` |
| `prior-work` | Says the work overlaps an existing paper or is incremental | Name the nearest work and the concrete axis of difference; concede real overlap; never answer with "first" or "novel" | `CLARIFY_EXISTING`, `ADD_CITATION`, `SOFTEN_CLAIM` |
| `unfair-baseline` | A weak, outdated or untuned baseline, or unmatched compute | Give the tuning protocol and budgets; rerun under matched conditions if allowed | `ACCEPT_EXPERIMENT`, `CLARIFY_EXISTING` |
| `claim-scope` | The claim is broader than the evidence | Narrow the claim to what the evidence supports; never defend wording above the project's claims licence | `SOFTEN_CLAIM`, `PARTIAL` |
| `clarity` | Notation, organization or missing definitions | Rewrite, add an example, point to the location | `ACCEPT_TEXT`, `ACCEPT_FIGURE` |
| `theory` | A gap in a proof, an unstated assumption, a loose bound | Point to the proof step, fix it, or state the assumption as a limitation | `ACCEPT_TEXT`, `CLARIFY_EXISTING`, `PARTIAL` |
| `cost` | Complexity, latency, memory or training cost | Measured numbers on stated hardware, taken from run outputs, or a complexity argument | `ACCEPT_ANALYSIS`, `CLARIFY_EXISTING` |
| `other` | None of the above | Restate the concern in one sentence, then classify again | — |

Handling rules:

- **Weakness or question.** A weakness claims a defect and needs evidence or a change. A question
  asks for information; a short direct answer with a pointer to the place in the paper serves it
  better than a long defence or an apology.
- **Split bundled items.** Treat a weakness that bundles two concerns (say, overlap with prior
  work and a missing ablation) as two items, each with its own action, and answer first the one
  the reviewer spent the most words on.
- **Unverified numbers.** Any number not yet traced to an output file is written `[TO VERIFY]`.
- **Size words need numbers.** An adverb of size ("significantly", "substantially") with no
  number behind it reads as filler; state the number instead.
- **"Future work" is not an answer** to a central concern unless the response also states what
  changed now: a narrowed claim, a new limitation, an added result.
