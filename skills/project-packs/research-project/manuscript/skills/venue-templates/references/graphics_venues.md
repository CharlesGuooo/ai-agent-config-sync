# 3D Vision and Graphics Venues

> **Pending confirmation.** This list (SIGGRAPH, SIGGRAPH Asia, ACM TOG, Eurographics and
> Computer Graphics Forum, 3DV, IEEE TVCG) is the maintainers' reading of "3D graphics" in this
> pack's AI scope and has not yet been confirmed by the person who set that scope. Treat it as
> provisional; venues may be added or dropped.

**Checked on the official pages on 2026-12-01.** Each entry names the cycle the page described
and whether its deadline had passed. Rules change every cycle, so these are starting points,
not limits to rely on.

**Read the current call first.** Open the call for the exact cycle, confirm every number you
use, and record its URL and date in the compliance note. Where a number is not marked as
checked, check the current call.

Graphics venues differ from ML conferences in three ways: journal and conference publication are
intertwined (SIGGRAPH papers can appear in ACM TOG, Eurographics papers in Computer Graphics
Forum, IEEE VIS papers in TVCG), a video is close to mandatory, and acceptance is often
conditional on a second review.

## SIGGRAPH

**Cycle checked:** SIGGRAPH 2027 (Anaheim, 8–12 Aug 2027); **open**: submission form 21 Jan 2027,
paper 28 Jan 2027. **Sources:** https://s2027.siggraph.org/program/technical-papers/,
https://s2027.siggraph.org/technical-papers-submissions-faq/,
https://s2027.siggraph.org/anonymity-policy/,
https://www.siggraph.org/preparing-your-content/author-instructions/

- **New in 2027: a single track.** Authors no longer choose a track, and there is no page limit.
  Accepted papers become Journal Papers (published in ACM TOG) or Conference Papers (SIGGRAPH
  Conference Proceedings); only submissions of at most nine pages excluding references, figures
  and tables counted, with no appendix in the main document, can be accepted as Conference Papers.
- Format: `\documentclass[acmtog,anonymous,review]{acmart}` with `\acmSubmissionID`, a recent
  `acmart` and author-year citations; altering the format means desk rejection. Every page carries
  the paper ID, and a representative image is required. Submission through Linklings.
- Double-blind, four reviews. Anonymity covers the paper, video, images, supplementary material,
  code, data and file metadata (do not narrate your own video). Preprints may not use the ACM
  TOG or ACM conference format.
- Supplementary: a video of at most five minutes and further material, each with a size cap in
  the call; reviewers view them at their discretion.
- AI: the call requires disclosing generative-AI use beyond grammar correction; citing material
  that does not exist means immediate rejection. ACM's own policy page (updated May 2026) no longer
  requires disclosure for writing help, but it defers to individual calls, so follow the call.
- Rebuttal: plain text, about 1,000 words. Acceptance is conditional, with a second review. One
  author presents in person. Dual submission means immediate rejection; revised or extended
  conference papers go to TOG directly.

## SIGGRAPH Asia

**Cycle checked:** SIGGRAPH Asia 2026 (Kuala Lumpur, 1–4 Dec 2026); deadline 12 May 2026, passed.
SIGGRAPH Asia 2027 (Tokyo) has no call yet. **Sources:**
https://asia.siggraph.org/2026/submissions/technical-papers/,
https://asia.siggraph.org/2026/submissions/technical-papers/anonymity-policy/

- 2026 still used two tracks: Journal (ACM TOG, no maximum length) or dual-track (conference
  eligible, with a page limit and figures-only pages). SIGGRAPH changed this model for 2027, so
  check whether SIGGRAPH Asia 2027 follows.
- Same ACM format, Linklings submission, double-blind review with four reviews, five-minute video,
  1,000-word rebuttal and in-person presentation as SIGGRAPH.

## ACM TOG (Transactions on Graphics)

**Cycle:** journal, submissions open all year. TOG's own author-guidelines page could not be
retrieved on 2026-12-01; what follows comes from ACM and SIGGRAPH pages. **Sources:**
https://mc.manuscriptcentral.com/tog, https://www.acm.org/publications/authors/submissions,
https://www.acm.org/publications/policies/new-acm-policy-on-authorship

- Direct submissions through ScholarOne, in the `acmtog` format; CCS concepts and keywords are
  required. SIGGRAPH and SIGGRAPH Asia Journal Papers also appear in TOG.
- Review model, length rules and video rules for direct submissions: check TOG's author
  guidelines (https://dl.acm.org/journal/tog/author-guidelines).
- ACM: not under review elsewhere (arXiv is not a prior venue); ACM is open access, with article
  processing charges for some authors.

## Eurographics and Computer Graphics Forum (CGF)

**Cycle checked:** Eurographics 2027 (Lucca, 10–14 May 2027); full-paper deadline 2 Oct 2026,
passed. CGF regular papers: all year. **Sources:** https://eg2027.isti.cnr.it/call-for-papers/,
https://eg2027.isti.cnr.it/presentation-policy/,
https://srmv2.eg.org/COMFy/Conference/EG_2027/Instruction,
https://www.eg.org/wp/eurographics-publications/cgf/computer-graphics-forum-faq/,
https://onlinelibrary.wiley.com/page/journal/14678659/homepage/forauthors.html

- Eurographics full papers are published in a special issue of CGF. Accepted regular CGF papers
  can be offered a presentation at a Eurographics conference.
- Eurographics: SRMv2 submission; the EG LaTeX package (`EGauthorGuidelines-conf-sub.tex`);
  double-blind two-step review with anonymised supplementary material. CGF regular papers use the
  `egPublStyle-cgf` package; anonymity is optional there.
- No maximum length; the recommendation (checked 2026-12-01) is up to 10 pages in CGF style
  including images and excluding references, and reviewers may mark down needless length.
- An AI Use Declaration Statement is made at submission. The rebuttal is brief and may not add
  new results. Accepted contributions not presented on site are not published. CGF uses UK
  English, and extended conference papers need substantial new content (check the FAQ).

## 3DV (International Conference on 3D Vision)

**Cycle checked:** 3DV 2027 (Thessaloniki, 6–9 Apr 2027); deadline 28 Aug 2026, passed.
**Sources:** https://3dvconf.github.io/2027/call-for-papers,
https://3dvconf.github.io/2027/author-guidelines, https://3dvconf.github.io/2027/author-faq

- OpenReview; the 3DV 2027 author kit (https://3dvconf.github.io/files/2027/author-kit-3DV2027.zip)
  is a branch of the CVPR 2026 template.
- Double-blind, three reviews; anonymise acknowledgments and supplementary material (titles in
  videos, attached papers).
- As checked on 2026-12-01: eight pages including figures and tables, plus pages containing only
  references; longer papers are rejected without review.
- Supplementary material may not add results on new datasets or from an improved method, and may
  not link to anonymous repositories or project pages.
- Each submission names an author who will review; significant negative impacts must be
  discussed; one author presents in person. A Nectar track showcases papers already accepted at
  major venues.

## IEEE TVCG and IEEE VIS

**Cycle checked:** TVCG, journal, all year; IEEE VIS 2026 (deadline 31 Mar 2026, passed); the VIS
2027 call is not posted. **Sources:** https://www.computer.org/csdl/journal/tg (Author
Information page), https://ieeevis.org/year/2026/info/call-participation/paper-submission-guidelines/,
https://tc.computer.org/vgtc/publications/journal/

- VIS full papers appear in a special issue of TVCG and use the VGTC TVCG journal template
  (https://github.com/ieeevgtc/tvcg-journal-latex); direct TVCG submissions use the IEEE
  Template Selector.
- TVCG review is single-anonymous by default (double-anonymous on request, at the editor's
  discretion); VIS allows double- or single-blind submission for the first review cycle.
- Length: TVCG regular papers have a page limit that includes references and biographies, with
  over-length charges; VIS 2026 allowed up to 9 pages of content plus 2 pages of further material.
  Check the current Author Information page and VIS call.
- AI-generated content is disclosed in the acknowledgments (IEEE policy). VIS acceptance can be
  conditional on a revision cycle; each paper is presented by an author, in person or pre-recorded.
