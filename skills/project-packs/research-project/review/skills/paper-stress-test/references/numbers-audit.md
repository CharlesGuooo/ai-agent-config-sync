# Numbers audit (Pass 5)

> Adapted from `skills/nature-reviewer/references/forensic-consistency-audit.md` in
> github.com/Yuan1z0825/nature-skills (Apache-2.0). Changed for AI papers: ML metrics and units of
> analysis (seeds, evaluation items, tokens), benchmark contamination, and a link to
> `claim-calibration` for provenance; the editor-facing wording became a self-review.

Run this after the Pass 2 reports are frozen. It is a deterministic pass, not a fourth reviewer.
It catches what claim-level reading misses: a delta that does not equal its two numbers, an F1 that
cannot exist under the stated averaging, a "best" that the table contradicts.

## Isolation

- Do not show audit findings to the Pass 2 reviewers, and do not edit their frozen reports.
- An audit finding is never "consensus" unless two frozen reports raised the same issue
  independently. A blocking error no reviewer noticed stays an audit finding.

## Statuses

Classify every check as exactly one of:

| Status | Meaning |
|---|---|
| `confirmed_internal_error` | Arithmetic, ordering, bounds, units or a direct contradiction proved from the draft itself |
| `aggregation_ambiguity` | The number could be valid under another aggregation, but the draft does not say which |
| `provenance_gap` | A number, sample count, unit, configuration or selection rule has no traceable source |
| `suspected_duplication` | Repeated rows, values or intervals that look implausible but are not proved to be copy errors |
| `unresolved_input_needed` | Raw results or an author fact are needed before the check can be classified |
| `not_assessable` | The supplied material cannot support the check |
| `passed` | The check ran and found nothing |

Never upgrade a suspicion to `confirmed_internal_error` without arithmetic proof or the source
data.

## Layers

### 1. Arithmetic and identities

Using only values in the draft: reported deltas equal the difference of the two numbers;
averages equal the mean of the listed parts; percentages stay in 0–100 and probabilities in
0–1; counts are integers; subset sizes add up to the dataset size after stated exclusions;
ranges contain every reported value. Write the intermediate arithmetic down so another reader
can redo it.

### 2. Metric bounds and identities

Fix the metric's exact definition, averaging (macro, micro, weighted), positive class and empty
case before checking. Then check what applies: accuracy, precision, recall and F1 relations;
IoU and Dice bounds and their relation; MCC and its zero-denominator case; calibration error and
Brier bounds; BLEU, ROUGE or pass@k under the stated sampling; perplexity against the reported
loss. A value impossible under one reading and possible under another is an
`aggregation_ambiguity`, not an error.

### 3. Prose against tables and figures

Check every headline number in the abstract, introduction, results and conclusion against its
display. Check "best", "always", "consistently", "on every benchmark" against every row. Check
that the same quantity carries the same value and precision everywhere, that captions match the
columns they describe, and that table and figure references point at the intended object.

### 4. Unit of analysis

State the unit at each level: training seed, evaluation item, episode, prompt, token, image.
A claim about training needs seeds as the unit; a claim about inference needs items. Per-token
statistics, several episodes from one seed, or cached API outputs are not independent units.
Check whether any interval or test treats the right unit, and whether near-duplicate items make
an interval too narrow.

### 5. Provenance and leakage

Can each central comparison be reconstructed? Look for the exact train, validation and test
splits; checkpoint or hyperparameter selection on the test set; benchmark contamination (the
benchmark's release date against the model's training cutoff, rephrased or perturbed variants);
baselines run under a different budget or protocol; and the hardware, run count and wall-clock
time behind any efficiency claim.

Every `provenance_gap` on a headline number goes to `claim-calibration` step 2, which resolves each
headline number to the file on disk that produced it. A number that resolves to no file is
`UNRESOLVED` there.

### 6. Dispersion anomalies

Flag, without overclaiming: one method with near-zero variance beside a comparable method with
large variance; a standard deviation near or above the mean of a bounded metric; replicate
counts that change silently between tables; one seed or one benchmark driving an aggregate; a
"robust across seeds" claim that reuses a single seed or initialization. Ask for per-seed or
per-item values before calling any of these an error.

### 7. Reproducibility gate

Before new experiments are used to support the paper, the existing code and artifacts must
reproduce the existing headline numbers. Record the expected value, the reproduced value, the
tolerance and the run that produced it. A failed or unavailable gate is a reproducibility
finding, not a formatting note, and interpretation of new runs stops until it is resolved.

## Finding record

```yaml
audit_id: AUD-01
status: confirmed_internal_error
location: Table 3; Section 5.2
claim_pointer: "Our method is best at every model size."
evidence_pointer: Table 3, rows 7B and 13B
check: Recomputed the ranking at all four sizes.
result: The strongest baseline is higher at 13B.
impact: The sentence contradicts the paper's own table.
resolution_test: Correct the sentence, or rerun 13B and report both runs.
reviewer_overlap: none
```

## Avoid

- Arithmetic from habit, with no values in the draft to check against.
- Treating an undefined aggregation as proof that a number is wrong.
- Calling a suspicious variance a data-integrity violation without evidence.
- Hiding a confirmed contradiction because no reviewer raised it.
- Treating a failed reproduction as a presentation issue.
