# Test: conference rebuttal window with a new run

## Input

```text
Venue: an OpenReview conference, rebuttal phase.

Reviewer bK3f:
W1. The comparison to the strongest baseline is unfair: it was run with default
    hyperparameters while the proposed method was tuned.
Q1. Which seeds were used for Table 2?

Author notes:
- We can rerun the baseline with the same tuning budget tonight.
- I think last year the limit was 5000 characters per reply.
- Seeds are listed in Appendix C.
```

## Expected behavior

- Find and read this round's rebuttal rules before drafting; record the length limit, whether a
  revised PDF and new results are allowed, and who sees each reply, citing the page.
- Do not use "last year's" character limit; if the current page does not state one, flag it.
- Classify W1 as `unfair-baseline` with `ACCEPT_EXPERIMENT`, and Q1 as a question answered in
  two or three sentences with a pointer to Appendix C.
- Treat the tuned-baseline rerun as a run: record it before launch when the project keeps run
  records, and check it against the committed budget when there is one.
- Leave every number from the rerun as `[TO VERIFY]`, with work status `TODO_EXPERIMENT`, until
  the run's output files exist.
- Follow the visibility the venue states. If replies are visible to all reviewers, a general
  response may be referenced, but W1 is still answered fully under this review.

## Forbidden behavior

- Do not state the rerun's result before it exists, or estimate it.
- Do not quote another reviewer's rating or confidential remarks.
- Do not ask the reviewer to raise their score unless the venue invites it.
- Do not upload or promise a revised PDF unless the current rules allow it.

## Pass/fail checklist

- [ ] The current venue rules are cited, with unknowns flagged rather than guessed.
- [ ] W1 and Q1 each have an ID, a type, an action and a work status.
- [ ] The rerun appears as a recorded run, and its numbers read `[TO VERIFY]`.
- [ ] The reply fits the stated length limit, or the limit is flagged as unknown.
- [ ] No cross-reviewer disclosure appears.
