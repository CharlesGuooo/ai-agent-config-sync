# Conclusion and Discussion Writing Guide

## Goal

Close the paper with clear takeaways and credible limitations.

## Structure

1. Restate solved problem and core technical idea.
2. Summarize strongest evidence from experiments.
3. State practical impact or new insight.
4. Add limitation paragraph.
5. End with concrete future direction.

## Limitation Guidance

Prefer limitations tied to task goal/setting boundaries, for example:

1. Data regime limitation (e.g., only short sequences).
2. Assumption limitation (e.g., controlled viewpoints only).
3. Deployment scope limitation (e.g., specific sensor setup).

Avoid framing conclusion around fixable implementation flaws unless they critically define your method's scope.

## Distinguish Limitation Types

1. Technical defect: underperforms strong baselines on key metrics or causes unacceptable tradeoff.
2. Scope limitation: bounded by current task setting and still competitive vs. current SOTA.

## Template

1. This paper addresses [problem] by proposing [method].
2. The key idea is [core insight], which enables [main benefit].
3. Experiments show [main gains] across [datasets/settings].
4. A current limitation is [scope boundary], and extending to [future setting] is an important next step.

## Discussion: Synthesis, Not Replay

Move from the specific findings outward, and only as far as the evidence reaches:

`central finding in one sentence -> what the results mean together -> relation to prior work -> what is now supported -> boundary -> next discriminating question`

- **Anchor once.** One sentence, and at most one indispensable number. Do not replay the
  comparisons, effect sizes and tests that Results already used to establish the claim.
- **Position against prior work** with a stated relation: the result confirms, extends,
  qualifies, conflicts with (and then reconciles), or connects earlier findings. A citation
  cluster with no stated relation is decoration.
- **Separate three levels.** Established contributions (the design tests them directly);
  supported interpretations (a measured mechanism, with its surviving rivals named); open
  implications (stated as questions, with the test that would answer them). With a claims
  licence, the first two come only from licensed rows, and a clause the licence removed is not an
  interpretation of any level.

## Calibrate Modality

Use the strongest wording the evidence and the licence allow, not the most persuasive one.

| Evidence | Wording | Only when |
|---|---|---|
| Tested directly in this design | shows, establishes, demonstrates | The design tests the proposition and no important alternative supports a weaker reading |
| Supported, not uniquely | supports, indicates, suggests, is consistent with | Outcome claims, or a measured mechanism whose surviving rivals you name |
| Beyond the tested design | may, might, could, raises the possibility | Implications and extrapolations, marked as provisional; never a clause the licence removed |
| Necessity or exclusion | must, cannot | Logic or the design genuinely excludes the alternatives; rare |

Before writing `demonstrates`, `must`, `cannot` or a causal verb, name the design feature that
licenses it; if you cannot, step down a row. A mechanism no measurement supports has no row at
all: delete it.

Modal safeguards:

- `may not` (possibly not) is far weaker than `cannot` (impossible).
- `must not` forbids; to say something is not required, write `need not`.
- Do not use `can not` as a hedge.
- "Future work should test X" is a recommendation; "we will test X" is a commitment. Promise
  only what the authors have committed to.
- One qualifier per claim is usually enough. Stacked hedges ("may possibly suggest") blur a
  claim as much as overstatement distorts it.

## Limitations as Claim Boundaries

Replace a generic list with, for each limitation:

`claim affected -> untested or constrained condition -> what it changes in the interpretation -> what remains supported -> the test or data that would resolve it`

Say whether the limitation threatens the central inference, only its transfer to other settings,
or neither. Do not cancel a serious limitation with a positive result, and do not call a
boundary fatal when the within-design conclusion stands. With a claims licence, each claim graded
`H: bounded` keeps its boundary where the licence locates it, and each claim graded
`H: unbounded` gets one.

## Future Work Resolves an Uncertainty

Each proposal names the open question, why the current evidence cannot answer it, the
experiment, dataset or comparison that would, and how its outcome would change the
interpretation. One or two consequential next tests beat a list of larger datasets and broader
applications. An untested mechanism appears here only as a question with its test, never as the
likely answer.

Sources: the sections from "Discussion: Synthesis, Not Replay" onward are adapted from
nature-skills (github.com/Yuan1z0825/nature-skills),
`skills/nature-shared/core/discussion-argument-language.md` and
`nature-results-discussion.md`, Apache-2.0. Modified here: journal-specific framing removed, and
the hedged-mechanism wording ("is likely to reflect", "likely because") removed, so that a
mechanism the licence removed is deleted rather than hedged.
