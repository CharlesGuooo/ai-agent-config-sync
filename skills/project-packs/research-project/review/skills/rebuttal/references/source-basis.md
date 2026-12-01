# Source basis

Use this file to keep `rebuttal` grounded in the venue's own rules. The skill was forked from a
Nature-journal response skill; its source hierarchy now points to AI venues first, and keeps a
journal-revision mode for journals such as TPAMI, JMLR, TMLR, RA-L and T-RO.

## Source hierarchy

1. The venue's **current** instructions for this round: the call for papers, the author guide
   or rebuttal instructions, and the decision letter or the review-platform message
   (OpenReview, CMT, ARR, a journal portal).
2. The venue's reviewer and area-chair guidelines for the same year. They say what reviewers
   were asked to judge, which is what a response has to answer.
3. For a journal revision: the journal's author instructions and the editor's letter.
4. Local manuscript facts supplied by the author.

If anything in this skill conflicts with the current venue page, follow the venue page. Rules
change every year; never carry last year's limits forward without reading this year's call.

## Where to look

These address patterns resolved on 2026-12-01; replace the year and confirm the page is the
current one.

| Venue | Author or rebuttal rules | Reviewer guidelines |
|---|---|---|
| NeurIPS | `https://neurips.cc/Conferences/<year>/CallForPapers` | `https://neurips.cc/Conferences/<year>/ReviewerGuidelines` |
| ICLR | `https://iclr.cc/Conferences/<year>/AuthorGuide` | `https://iclr.cc/Conferences/<year>/ReviewerGuide` |
| ICML | `https://icml.cc/Conferences/<year>/CallForPapers` | linked from the call |
| CVPR | `https://cvpr.thecvf.com/Conferences/<year>/AuthorGuidelines` | linked from the author guidelines |
| ACL venues via ARR | `https://aclrollingreview.org/authors` | linked from the ARR site |
| TMLR | `https://jmlr.org/tmlr/author-guide.html` | linked from the author guide |
| OpenReview mechanics | `https://docs.openreview.net/` | — |

For other venues (CoRL, RSS, ICRA, IROS, ICCV, ECCV, Interspeech, ICASSP, SIGGRAPH and the
journals), find the same three things on the venue's site: the author guide for this round, the
reviewer guidelines, and the platform's rules for responses.

## Implementation implications

- The point-by-point response is the default structure; the venue decides its container (one
  forum reply per review, a general response, a PDF, or a letter).
- Every reviewer criticism is answered, justified, or flagged as unresolved.
- Cross-references between reviewers are allowed only where the venue makes all reviews visible
  to all reviewers; see `venue-mechanics.md`. In a mutually blind journal process they are not.
- A cover letter is journal material: draft it when the user asks for one or for a complete
  journal revision package.
- Write every response as if it may become public: many venues publish reviews and responses.
- Do not overstate the authority of general advice; the venue's page is the rule.
