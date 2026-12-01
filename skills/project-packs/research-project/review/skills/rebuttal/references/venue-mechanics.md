# Venue mechanics: read the current call before drafting

Rebuttal rules differ by venue and change every year. This file holds only what is stable: the
questions to answer from the current call, and the rules for results produced during the window.
It deliberately states no limit, date or permission for any venue.

## Step 0: read the current call

Find this round's pages (`source-basis.md`, "Where to look") and answer every row from them,
citing the page. Never fill a row from memory or from another year: write `not stated in <page>`
and flag it.

| Question | Why it matters |
|---|---|
| **Phase**: rebuttal window, author–reviewer discussion, AC discussion, or journal revision; the deadline and its time zone | What can still change, and when replies stop being read |
| **Length**: the limit per reply, per review or in total; whether a general response is allowed | The platform may cut the end of an over-long reply |
| **Revised paper**: whether a revised PDF may be uploaded, only a short PDF of new figures or tables, or text only | Whether "we revised Section 4" is possible, and whether `package-consistency-audit.md` applies |
| **New experiments**: whether new results may appear in the response at all | Whether a new run can be cited |
| **Links**: whether external links (anonymised code, figures) are allowed | Link and anonymity policies differ |
| **Visibility**: who sees each reply (that reviewer, all reviewers, the AC, the public) and when | Which visibility model below applies |
| **AC-only channel**: whether a confidential comment to the AC or editor exists, and what it is for | Use it only for what the venue allows |
| **Anonymity**: what double-blind review forbids in the response | No identifying links, acknowledgements or self-citations that reveal authorship |

Put the answers in the strategy summary as `Venue rules (read <date>)`.

## Visibility models

- **Mutually blind** — the journal default, and the default whenever the venue's rules are
  unknown. One standalone response per reviewer, no cross-references, an internal master tracker.
  `response-structure.md`, `difficult-cases.md` and `tests/reviewer-visibility.md` describe it.
- **Shared forum** — typical of OpenReview conferences, where replies under each review are
  usually visible to every reviewer of the paper and the AC, and may later become public. A
  general response for shared concerns plus one reply per review is the common shape. Even here,
  answer each reviewer's central concern under their own review rather than with a bare "see the
  general response"; never quote one reviewer's rating or confidential remarks to another; and
  keep anything meant only for the AC in the AC-only channel.

If the platform's visibility is unclear, use the mutually blind model and flag the question.

## Experiments run during the window are runs like any other

- A new result comes from a run. If the project keeps run records, record the run before
  launching it and cite the files it writes; if the project has a committed compute budget,
  check what is left first. A run that would exceed the budget, change the selected idea, or
  strengthen a claim beyond the project's claims licence (`CLAIMS-LICENCE.md`) is a decision for
  the human, not for the rebuttal.
- Numbers in a response are copied from the run's output files, never from memory or a draft.
  Until that file exists, the slot reads `[TO VERIFY]` and the item stays `TODO_EXPERIMENT`
  (or `REPORTED_DONE_UNVERIFIED` when the author says it ran but supplied no output).
- State what was run and under which matched conditions: data, seeds, budget, the baseline's
  tuning. One seed of a new baseline is not "we added the baseline".
- If the new result weakens a claim, say so and narrow the claim. If the project has a claims
  licence, rerun `claim-calibration` on the affected claim before changing any wording.
- A promise for the camera-ready ("we will add X") is a commitment: make it only with the
  author's approval, and list it in the manuscript change checklist.

## Do not

- Carry last year's limits forward.
- Upload a revised PDF where the venue forbids it, or use links to get around a length limit.
- Use the AC channel to argue science the reviewers cannot see or answer.
- Ask reviewers to change their ratings unless the venue explicitly invites it.
