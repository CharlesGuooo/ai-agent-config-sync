# Conference Formatting Requirements

Current-year conference rules change independently by track. Use this guide to find the authoritative source and to understand the scope of the rule; do not carry a page limit or style file into another year.

**Reviewed:** 2026-10-01; NeurIPS tracks, CVPR 2027, ECCV, ICCV and COLM added 2026-12-01.
Robotics venues are in `robotics_venues.md`, speech and ML-systems venues in
`speech_systems_venues.md`, 3D vision, graphics and multimedia venues in `graphics_venues.md`, and the
paper checklists in `checklists.md`.

**Read the current call first.** Every entry below is a dated snapshot of a cycle that may
already be closed. Before planning pages or sections, open the official call for the cycle you
are submitting to, confirm each number you rely on, and record the URL and date in the
compliance note.

## How to Use This Guide

For every submission, record:

1. conference year and track;
2. initial, rebuttal, or camera-ready stage;
3. official author-instruction URL and date checked;
4. page-limit scope, including references and appendices;
5. anonymity and external-link policy; and
6. exact official template package.

Official instructions and files override every summary below.

## Verified 2026 ML and Vision Snapshots

### NeurIPS 2026 — Main Track

**Official sources**

- Call for Papers: https://neurips.cc/Conferences/2026/CallForPapers
- Main Track Handbook: https://neurips.cc/Conferences/2026/MainTrackHandbook
- Official formatting package: linked from the Call for Papers

**Initial submission**

- Up to **9 content pages**, including figures.
- References, optional technical appendices, and the mandatory checklist are outside the initial content limit; acknowledgments must be omitted for review.
- Camera-ready main content may use **10 pages**. The `neurips-2026` helper preset remains the 9-page initial limit.
- Omit both the `final` and `preprint` style options; the official style then anonymizes the submission and adds line numbers.
- Do not include acknowledgments in the anonymized submission.
- The **NeurIPS Paper Checklist is required**; omitting it can cause desk rejection.
- Technical appendices may be included after the references. Reviewers are not required to rely on them.

**Template rule**

Use the exact NeurIPS 2026 package. The bundled `assets/journals/neurips_article.tex` is only a wrapper and requires the official `neurips_2026.sty` and checklist files. The official 2026 kit (`neurips_2026.tex`, `checklist.tex`, `neurips_2026.sty`) is at https://media.neurips.cc/Conferences/NeurIPS2026/Formatting_Instructions_For_NeurIPS_2026.zip (checked 2026-12-01). Checklist items and how to answer them: `checklists.md`.

### NeurIPS 2026 — Evaluations & Datasets Track

**Official source** (checked 2026-12-01): https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets

- Formerly the Datasets & Benchmarks Track; it "follows the NeurIPS Main Track Call for Papers in terms of requirements and timelines", so the main-track page limit and checklist apply.
- Authors of datasets must document them in the Croissant machine-readable format and include the Croissant file with the OpenReview submission; the 2026 call requests both the core and the Responsible AI fields.
- Datasets and code must be properly hosted, accessible to reviewers, ACs and SACs, and clearly documented at submission; code release is required at submission when the primary contribution is a reusable executable artifact; accepted papers must have code and datasets documented and public by the camera-ready deadline. Non-compliance justifies desk rejection.
- Review is double-blind by default; a dataset that cannot be anonymised can request single-blind review in the submission form. All papers use the default double-blind LaTeX format.
- Writing the paper itself: `paper-writing`'s `references/benchmark-paper.md`.

### NeurIPS 2026 — Position Paper Track

**Official source** (checked 2026-12-01): https://neurips.cc/Conferences/2026/CallForPositionPapers

- A position paper argues for what should be done, rather than reporting an advance already made; the central claim must be statable in under three sentences. Literature reviews, and papers that fit another track, are out.
- Same formatting as the main track, including the 9-page limit and double-blind preparation; the kit option is `\usepackage[position]{neurips_2026}`. No paper checklist is required for position papers.
- Required wording: the title states the position; the abstract contains "This position paper argues that …"; the introduction states the position in bold. An optional Alternative Views section goes in the main body, not an appendix. A rationale of at most 250 words goes in the submission form, not the paper.
- AI use is stricter than the main track: the paper must be substantially written by the human authors, with AI limited to copy-editing.
- Judged on novelty, rigour and significance of the contribution to a debate of contemporary interest, on being well argued, and on inviting discussion and refutation.
- Writing the paper itself: `paper-writing`'s `references/position-paper.md`.

### ICML 2026 — Main Track

**Official sources**

- Author Instructions: https://icml.cc/Conferences/2026/AuthorInstructions
- Call for Papers: https://icml.cc/Conferences/2026/CallForPapers
- Official style package: https://media.icml.cc/Conferences/ICML2026/Styles/icml2026.zip

**Initial submission**

- Main body: up to **8 pages**.
- References and appendices may use additional pages and remain in the same PDF.
- Submissions must use LaTeX, be anonymized, and follow the official style.
- The camera-ready version permits one extra main-body page.
- Material essential to evaluation belongs in the main body; reviewers may decline to read appendices or separate supplements.

### ICLR 2026

**Official source**

- Author Guide: https://iclr.cc/Conferences/2026/AuthorGuide

**Initial submission**

- Main text: up to **9 pages**.
- References do not count toward the limit.
- Appendices may use additional pages, but reviewers are not required to read them.
- Submissions are double blind; identifying information in the paper or supplement can cause desk rejection.
- Use the `iclr2026` package linked by the Author Guide.

**Later stages**

- The discussion/rebuttal and camera-ready limit increases to **10 main-text pages**.
- Do not apply that later-stage allowance to the initial submission.

### CVPR 2026

**Official source**

- Author Guidelines: https://cvpr.thecvf.com/Conferences/2026/AuthorGuidelines

**Initial submission**

- Main paper: up to **8 pages**, including figures and tables.
- Additional pages may contain cited references only.
- Use the official CVPR 2026 author kit linked by the Author Guidelines.
- Papers must be anonymized. Identifying acknowledgments, grant IDs, videos, attached papers, or external links can violate anonymity.
- External links that expand submitted content or bypass length restrictions are prohibited.

**Rebuttal**

- The rebuttal is a one-page PDF using the rebuttal template from the author kit.
- CVPR discourages new contributions or unrequested experimental results in rebuttals; a general recommendation to add new experiments does not override this policy.
- It must remain anonymous and may not add external material.

**Author kit:** "CVPR 2026 Submission Template", https://github.com/cvpr-org/author-kit/archive/refs/tags/CVPR2026-v1(latex).zip (checked 2026-12-01; includes the rebuttal template).

### CVPR 2027

**Official sources** (checked 2026-12-01): https://cvpr.thecvf.com/Conferences/2027/CallForPapers, https://cvpr.thecvf.com/Conferences/2027/AuthorGuidelines

- The paper deadline (16 November 2026) has passed; the kit is at https://media.eventhosts.cc/Conferences/CVPR2027/author-kit-CVPR2027-v1-latex.zip.
- New in 2027: every submission must include a section titled "LLM Usage Statement" after the main text and before the references. It does not count toward the page limit, and a paper without it is rejected without review. The call said the detailed LLM guidelines were still being finalised; re-read them before the camera-ready.

### ECCV 2026 (biennial, even years)

**Official sources** (checked 2026-12-01): https://eccv.ecva.net/Conferences/2026/CallForPapers, https://eccv.ecva.net/Conferences/2026/SubmissionPolicies, https://eccv.ecva.net/Conferences/2026/AuthorGuide

- Up to 14 pages including figures and tables, in Springer's LNCS style, plus pages containing only cited references; no appendices in the main submission (they go in the supplementary material, which has its own deadline). Camera-ready: 15 pages excluding references.
- Use the "ECCV 2026 Author Kit for LaTeX" (https://github.com/paolo-favaro/paper-template); the template changed since ECCV 2024, and another font means desk rejection. Word users must use the official Springer LNCS Word template.
- Double-blind; reviews and responses are never made public.
- Supplementary material may hold videos, proofs, extra figures and analyses, but not results from an improved method or a corrected paper; no links in it.
- Rebuttal: one page including references, two-column, on the ECCV rebuttal template; longer responses are not reviewed.
- Dual submission: nothing substantially similar under review elsewhere during the review period; a "publication" is a written work longer than four pages excluding references, and arXiv preprints are not publications.
- The 2026 conference has taken place; the next ECCV is 2028. Read its call when posted.

### ICCV (biennial, odd years)

**Official source** (checked 2026-12-01): https://iccv.thecvf.com/Conferences/2025/AuthorGuidelines

- ICCV 2025: up to eight pages including figures and tables, in the ICCV style, plus pages containing only cited references; longer papers are rejected without review. Kit: https://media.eventhosts.cc/Conferences/ICCV2025/ICCV2025-Author-Kit-Feb.zip.
- Double-blind; reviews never public. Paper and supplementary share one deadline; supplementary links only when absolutely necessary, under the call's conditions.
- Rebuttal: one page on the kit's rebuttal template, with no links to external material.
- Dual submission counts a 20% overlap as substantially similar; a publication is longer than four pages excluding references.
- ICCV 2027 (Hong Kong) has a site but no paper call yet; do not assume the 2025 rules carry over.

### COLM 2026

**Official sources** (checked 2026-12-01): https://colm.cc/Conferences/2026/CallForPapers, https://colm.cc/Conferences/2026/SubmissionInstructions (colmweb.org now redirects to colm.cc)

- Strict 9-page limit for the main text, with unlimited pages for citations and for appendices after the bibliography; reviewers need not read appendices. Optional ethics statement, reproducibility statement and acknowledgment, at most one page each, do not count.
- COLM uses its own template (https://github.com/COLM-org/Template/releases/tag/2026); do not let packages such as `geometry` alter its parameters. The bundled `assets/venues/colm2025/` kit is a year older.
- Double-blind; accepted papers and their reviews are made public after decisions.
- LLM use must be disclosed in the paper, except minor help with writing or code.
- No simultaneous review at another conference. The 2027 call is not posted yet.

## ARR and CHI 2026

- [ARR current call](https://aclrollingreview.org/cfp): long/short papers use 8/4 content pages; Limitations are required after the conclusion, outside the content limit. Verify appendix and ethical-considerations placement in the call. ARR reviews are not public merely because the system uses OpenReview. The October 2026 cycle introduces a qualified service-contributor requirement and capacity caps; check the call before promising review.
- [CHI 2026 papers](https://chi2026.acm.org/authors/papers/) and [publication formats](https://chi2026.acm.org/chi-publication-formats/): review uses a single-column anonymous manuscript. For LaTeX, use `\documentclass[manuscript,review,anonymous]{acmart}`, not the legacy `sigchi` option. Final production goes through TAPS.

## Other Conference Families

The following links are discovery starting points, not cached requirements.

| Venue/family | Official starting point | Template rule |
|---|---|---|
| AAAI | https://aaai.org/conference/aaai/ | Use the target year's author kit |
| IJCAI | https://www.ijcai.org/ | Use the target year's call and style |
| ACL / ARR | https://aclrollingreview.org/ | Check ARR submission requirements and the committing venue |
| EMNLP | https://sigdat.org/ | Check the current call and ACL style package |
| ACM CHI | https://chi.acm.org/ | Check the current papers track and ACM workflow |
| ACM SIGKDD | https://kdd.org/ | Check the exact track; limits differ |
| ACM SIGIR | https://sigir.org/ | Check the target year's call |
| USENIX Security | https://www.usenix.org/conferences/security | Check the current submission cycle and artifact rules |
| IEEE conferences | https://conferences.ieeeauthorcenter.ieee.org/ | Use the conference-selected IEEE template |
| CoRL, RSS, ICRA, IROS | See `robotics_venues.md` | Dated 2026-12-01 notes and official links |
| Interspeech, ICASSP, MLSys | See `speech_systems_venues.md` | Dated 2026-12-01 notes and official links |
| SIGGRAPH, SIGGRAPH Asia, I3D, Eurographics and the CGF venues, 3DV, IEEE VR, ISMAR, CVM, ACM MM, ICME | See `graphics_venues.md` | Dated 2026-12-01 notes and official links |

Do not assume that last year's page limit, review model, supplement policy, or class options survived unchanged.

## Official Template Workflow

1. Download the package from the conference's official author page.
2. Keep all `.sty`, `.cls`, bibliography, and checklist files together.
3. Compile the sample before editing.
4. Copy the sample and replace content without changing layout commands.
5. Preserve submission mode for review; enable camera-ready options only after acceptance.
6. Re-download the package if the organizers announce a revision.

Avoid unofficial mirrors when an official package exists. Do not rename an old style file to a new year.

## Blind-Review Checklist

Check the manuscript, supplement, source archive, PDF metadata, figures, and linked resources.

- Remove names, affiliations, emails, acknowledgments, grant numbers, and institution-identifying text when required.
- Follow the venue's self-citation policy; do not automatically replace every self-citation with “Anonymous.”
- Remove identifying paths, usernames, comments, Git metadata, document properties, and image metadata.
- Use only external links permitted by the current policy.
- Ensure code and data packages are anonymized if submitted for review.
- Do not disclose the submission's venue status where the conference prohibits it.

## Page-Limit Interpretation

“Eight pages” is incomplete without scope. Record whether the limit applies to:

- main text only;
- figures and tables;
- acknowledgments;
- references;
- appendices;
- checklists or impact statements; and
- the combined PDF or a separate supplement.

When using `scripts/validate_format.py`, supply `--content-pages` after manually counting according to this scope. Total PDF pages alone cannot establish compliance.

## Supplementary Material

- Put claims essential to acceptance in the main paper.
- Treat appendices as optional reading unless the current instructions say otherwise.
- Apply the same anonymity rules to supplements.
- Check file count, type, and size limits.
- Do not use links or supplements to evade the main-paper limit.
- Confirm whether code/data uploads share the paper deadline.

## Camera-Ready Preparation

After acceptance:

1. switch to the official final/camera-ready mode;
2. add authors and permitted acknowledgments;
3. apply the camera-ready page allowance, if any;
4. complete rights, licensing, accessibility, and metadata forms;
5. include only accepted and permitted supplementary material; and
6. inspect the publisher or proceedings proof.

Submission and camera-ready rules are different contracts. Re-verify both.
