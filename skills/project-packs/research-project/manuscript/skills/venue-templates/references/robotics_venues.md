# Robotics and Embodied-AI Venues

**Checked on the official pages on 2026-12-01.** Each entry names the cycle the page described
and whether its deadline had passed. Rules change every cycle, so these are starting points,
not limits to rely on.

**Read the current call first.** Open the call for the exact cycle and track you are submitting
to, confirm every number you use, and record its URL and date in the compliance note. Where a
number below is not marked as checked, it was not verifiable: check the current call.

Across these venues three things recur: a supplementary video is part of the submission, the
IEEE Robotics and Automation Society (RAS) double-anonymous rules govern ICRA, IROS, RA-L and
T-RO, and in-person presentation is usually required.

## CoRL (Conference on Robot Learning)

**Cycle checked:** CoRL 2026 (Austin, 9–12 Nov 2026); paper deadline 28 May 2026, passed. No 2027
call yet. **Sources:** https://www.corl.org/contributions/call-for-papers,
https://www.corl.org/contributions/instruction-for-authors,
https://www.corl.org/contributions/instruction-for-rebuttal

- Single-track conference; proceedings in PMLR. Submission on OpenReview; LaTeX template linked
  from the author instructions (`\usepackage[final]{corl_2026}` for the camera-ready).
- Double-blind; after decisions, accepted papers and their reviews are public and de-anonymised.
- 2026: 8 pages for the main paper; acknowledgments, references and an optional appendix do not
  count, but the **mandatory Limitations section counts** toward the 8 pages. Reviewers need not
  read the appendix. Camera-ready: 9 pages of main text.
- Submissions without a robotics focus are returned without review.
- Supplementary: one zip on OpenReview with a video (2026: at most 250 MB, about 3 minutes
  suggested); PMLR does not take videos at camera-ready.
- Generative-AI use is disclosed in the submission form; papers citing references that do not
  exist are desk rejected.
- Dual submission is not allowed by default (arXiv is fine); the author list freezes at the
  abstract deadline; at least one author must review. Rebuttal (for papers not rejected in the
  first round) is a one-page PDF on the CoRL template.

## RSS (Robotics: Science and Systems)

**Cycle checked:** RSS 2027 (Athens, 6–11 Jul 2027); **open**: the Stage 1 extended-abstract
deadline is 4 Dec 2026. **Sources:** https://roboticsconference.org/information/cfp/,
https://roboticsconference.org/information/author-faq/,
https://roboticsconference.org/information/reviewer-guidelines/

- New in 2027: a **two-stage** process. Stage 1 is an extended abstract (up to 5 pages of content
  plus 1 page of references, any appendix inside the 5 pages, no supplementary material) that
  must fully state the problem, hypotheses and methodology. Stage 2 is the full paper (strict
  maximum of 8 pages excluding references) with supplementary material, videos included.
- OpenReview; official LaTeX and Word templates (do not modify the formatting; no page numbers).
  New OpenReview profiles without an institutional e-mail can take up to two weeks to approve.
- Submissions must be anonymised; no links to external sites, even anonymous ones. Reviewer and
  chair names are published for accepted papers.
- LLM use is allowed for authors, and disclosure is encouraged but not mandatory. Fabricated
  content, including hallucinated citations, and hidden instructions in a manuscript are banned.
  The programme chairs run local LLM tools on submissions, with no opt-out.
- A paper under review elsewhere must be withdrawn there before the RSS deadline. Promising code
  or data and not releasing it by the camera-ready is a breach of commitment. Negative results
  are not grounds for rejection.

## ICRA (IEEE International Conference on Robotics and Automation)

**Cycle checked:** ICRA 2027 (Seoul, 24–28 May 2027); paper deadline September 2026, passed.
**Sources:** https://2027.ieee-icra.org/contribute/call-for-icra-2027-papers-now-accepting-submissions/,
https://ras.papercept.net/conferences/support/tex.php,
https://www.ieee-ras.org/publications/rules-for-the-double-anonymous-review-process/

- Submission through PaperPlaza (PaperCept); two-column ICRA format with the `ieeeconf` class;
  no Type 3 fonts.
- Double-anonymous under the RAS rules: no names or affiliations anywhere, including the
  supplementary material; remove lab names and logos from figures and videos; blur faces;
  anonymise links; arXiv is allowed.
- 2027: 8 pages for the complete paper, references and acknowledgments **included**; papers over
  the limit are returned without review. Supplementary material must fit inside those pages, apart
  from one video (2027: at most 20 MB and 180 s), which must accompany the initial submission.
- AI-generated content is disclosed in the acknowledgments; AI tools cannot be authors; material
  from a manuscript under review must not be processed by an AI system.
- On-site presentation only. All co-authors are entered at first submission.
- Journal papers (RA-L, T-RO) can transfer in to be presented; see below.

## IROS (IEEE/RSJ International Conference on Intelligent Robots and Systems)

**Cycle checked:** IROS 2026 (Pittsburgh, 27 Sep–1 Oct 2026); paper deadline 2 Mar 2026, passed.
IROS 2027 (Florence) has no call yet. **Sources:** https://2026.ieee-iros.org/contribute/call-for-papers/,
https://www.ieee-ras.org/conferences-workshops/financially-co-sponsored/iros/
(`www.iros2026.org` is not the official site; use the `ieee-iros.org` domain linked from IEEE RAS.)

- PaperPlaza; PaperCept LaTeX and Word templates; double-anonymous under the RAS rules (the call
  suggests the `censor` package to redact names).
- 2026: up to eight pages **including** references and appendices; the old 6+2 model with paid
  extra pages is gone.
- One short video can accompany the paper (2026: one minute, up to 10 MB).
- AI use disclosed in the acknowledgments; in-person presentation required. The RA-L+IROS
  submission option no longer exists; accepted RA-L papers transfer instead.

## IEEE RA-L (Robotics and Automation Letters)

**Cycle:** journal, submissions open all year. **Sources:**
https://www.ieee-ras.org/publications/ra-l/ra-l-information-for-authors/,
https://www.ieee-ras.org/publications/ra-l/submission-procedures/,
https://www.ieee-ras.org/publications/ras-journal-to-conference-transfer-guide/

- PaperPlaza (`ras.papercept.net/journals/ral`). The first submission uses the RAS conference
  format (`ieeeconf`); the final version uses the journal class (`IEEEtran`).
- Double-anonymous; no cover page.
- As checked on 2026-12-01: six pages, plus at most two extra pages at a charge, everything
  included (figures, tables, appendices, references). Supplementary text and figures are not
  allowed; one video (multimedia zip, 50 MB) is reviewed with the paper.
- **Conference route:** an accepted letter can be transferred to ICRA or IROS within 270 days of
  acceptance and presented at one of them, in person; it appears in RA-L on IEEE Xplore, not in
  the proceedings. Each conference has a transfer window; check the transfer guide.
- RA-L does not consider papers under review at a conference. Revisions are due within 30 days.
  RAS policy: AI-generated content disclosed in the acknowledgments; an AI-generated figure names
  the tool and the prompt in its caption.

## IEEE T-RO (Transactions on Robotics)

**Cycle:** journal, submissions open all year. **Sources:**
https://www.ieee-ras.org/publications/t-ro/t-ro-information-for-authors/,
https://www.ieee-ras.org/publications/t-ro/submission-procedures/,
https://www.ieee-ras.org/publications/t-ro/t-ro-faq/

- PaperCept (`ras.papercept.net/journals/tro`); two-column `IEEEtran` journal format.
- Double-anonymous since January 2025 (some older text on the same page still describes author
  names on the first page; follow the newer rule and check).
- As checked on 2026-12-01: first submissions at most 18 pages, final regular papers at most 20,
  with a mandatory charge for each page beyond 12; the limits include references and
  biographies. No supplementary files: everything reviewed is in the paper, apart from multimedia
  attachments (videos or datasets, zip up to 50 MB). A graphical abstract is required.
- **Conference route:** regular papers whose key ideas have not appeared in conference
  proceedings can be presented at ICRA or IROS, transferred within 270 days of acceptance.
- T-RO does not consider papers under review at a conference; authors agree to review up to three
  T-RO submissions if asked.
