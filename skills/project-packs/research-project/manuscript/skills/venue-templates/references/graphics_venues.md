# 3D Vision, Graphics and Multimedia Venues

> **Scope, settled on 2026-12-01.** Most AI work in 3D vision and graphics is published at CVPR,
> ICCV, ECCV, NeurIPS and ICLR, which `conferences_formatting.md` covers: about 62% of 555 highly
> cited 2023–2025 papers in a Semantic Scholar sample. This file covers where the rest goes. The
> venues were chosen from that sample, the 2026 CCF list (7th edition), CSRankings and Google Scholar
> Metrics. IEEE VIS is a visualization venue and is left out; HPG is named under I3D only.

**Checked on the official pages on 2026-12-01.** Each entry names the cycle the page described
and whether its deadline had passed. Rules change every cycle, so these are starting points,
not limits to rely on.

**Read the current call first.** Open the call for the exact cycle, confirm every number you
use, and record its URL and date in the compliance note. Where a number is not marked as
checked, check the current call. "Not retrieved" means no official page gave the fact.

Graphics venues differ from ML conferences in three ways: journal and conference publication are
intertwined (SIGGRAPH papers can appear in ACM TOG, Eurographics papers in Computer Graphics
Forum, IEEE VR and ISMAR papers in TVCG), a video is close to mandatory, and acceptance is often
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

## I3D (ACM SIGGRAPH Symposium on Interactive 3D Graphics and Games)

**Cycle checked:** I3D 2027 (May 2027; dates and place to be confirmed); **open**: papers due
4 Feb 2027. **Sources:** https://i3dsymposium.org/2027/cfp.html, https://i3dsymposium.org/2027/

- Published in PACMCGIT (Proceedings of the ACM on Computer Graphics and Interactive Techniques);
  submission through EasyChair. Real-time neural rendering is published here.
- ACM `acmsmall` format. As checked on 2026-12-01: at most 16 pages including appendices,
  excluding references.
- Double-blind. Supplementary material is optional and outside the page limit; a video is required
  for work involving motion or animation.
- AI: the call names no rule beyond ACM's publication policies.
- No rebuttal: two rounds, the second checking the mandatory changes. One author registers and
  presents in person; papers without a presenter may not be published.
- HPG (High-Performance Graphics) also publishes in PACMCGIT and meets alongside EGSR in 2027;
  read its own call.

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

CGF also carries the journal papers of four smaller venues, all submitted through SRM:

- **Pacific Graphics.** PG 2026 (Singapore, 6–9 Oct 2026; papers due 8 Jun 2026, passed); PG 2027
  not announced. Authors choose journal only (a CGF special issue, about 10–12 pages recommended)
  or journal and conference (PG proceedings in the EG Digital Library, about 7–8 pages excluding
  references and figure-only pages). The PG LaTeX package (`egPublStyle-PG2026.zip`), doubly
  anonymous review, a rebuttal after the first cycle, then a final revision. Video, AI-use and
  presentation rules: not retrieved. **Source:** https://pacificgraphics2026.github.io/cfp.html
- **SGP** (geometry processing). SGP 2026 (Bern, 1–3 Jul 2026; two rounds in February and April
  2026, both passed): a regular CGF issue, about 10 pages recommended including images and excluding
  references, dual-anonymous, conditional acceptance then revision. SGP 2027: not retrieved.
  **Source:** https://sgp26.org/submit/
- **SCA** (computer animation). SCA 2026 (Barcelona, 8–10 Jul 2026, passed) moved full papers from
  PACMCGIT to CGF: the EG template, about 10 pages excluding references, dual-anonymous under
  SIGGRAPH's anonymity policy, supplements including video up to 500 MB, the Eurographics AI
  guidelines, two review rounds and one full registration per paper. SCA 2027 not announced.
  **Sources:** https://computeranimation.org/, https://computeranimation.org/instructions.html
- **EGSR** (rendering). EGSR 2026 (Bordeaux, 1–3 Jul 2026; papers due 15 Apr 2026, passed): each
  accepted paper goes to CGF or, as a conference paper, to the EG Digital Library. The EGSR
  template from SRM; no fixed length, with more than 12 pages exceptional; fully double-blind; at
  least four reviews and a rebuttal. AI is allowed for tasks such as grammar correction, and
  citing work that does not exist can mean rejection. One author presents in person. EGSR 2027
  (Lugano, 5–7 Jul 2027) has no call yet. **Sources:** https://egsr2026.inria.fr/call-for-papers/,
  https://egsr2027.usi.ch/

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

## IEEE TVCG (Transactions on Visualization and Computer Graphics)

**Cycle checked:** journal, all year. **Sources:** https://www.computer.org/csdl/journal/tg (Author
Information page), https://tc.computer.org/vgtc/publications/journal/

- Direct submissions use the IEEE Template Selector. Review is single-anonymous by default
  (double-anonymous on request, at the editor's discretion).
- Length: regular papers have a page limit that includes references and biographies, with
  over-length charges. Check the current Author Information page.
- IEEE VR and ISMAR journal-track papers, and some CVM full papers, are published in TVCG; see
  their entries. IEEE VIS full papers appear there too, but VIS is a visualization venue, outside
  this file's scope: read its own call.
- AI-generated content is disclosed in the acknowledgments (IEEE policy).

## IEEE VR and ISMAR

**Cycle checked:** IEEE VR 2027 (Melbourne, 27 Feb–3 Mar 2027): papers due 31 Aug 2026, passed;
revisions due 31 Dec 2026. ISMAR 2026 (Bari, 5–9 Oct 2026): papers due 16 Mar 2026, passed; no
ISMAR 2027 call yet. **Sources:** https://ieeevr.org/2027/contribute/papers/,
https://www.ieeeismar.net/2026/call-for-papers,
https://www.ieeeismar.net/2026/guidelines/author-guidelines

- One review, two outcomes: a TVCG special-issue paper or a conference paper on IEEE Xplore.
  Avatars and neural rendering for XR are published here.
- The IEEE VGTC conference template (https://tc.computer.org/vgtc/publications/conference/), not
  the TVCG journal template; a wrong template can mean desk rejection. Submission through PCS.
- As checked on 2026-12-01: 4–9 pages of content excluding references. VR 2027: references at most
  2 pages, and appendices count toward the 9. ISMAR 2026: at most 11 pages in total.
- Double-blind, self-citation in the third person; arXiv preprints are allowed but can break
  anonymity. ISMAR also forbids saying publicly that the work is under submission there.
- Supplementary material goes in separate files. VR encourages anonymised videos; ISMAR videos run
  at most five minutes, and supplements may not extend the page limit.
- AI: IEEE policy. Disclose AI-generated content in the acknowledgments, naming the system, the
  sections and the extent; ISMAR asks for every generative-AI use.
- Review: VR has no rebuttal but two cycles (conditional acceptance, then a checked revision);
  ISMAR 2026 had one cycle with a rebuttal, and a senior author reviews at least three papers.
- Presentation: VR requires it in person (online only in exceptional cases, requested at least a
  month ahead). ISMAR presents every paper orally and withdraws papers with no fully registered
  author; its in-person rule: not retrieved.

## Computational Visual Media (CVM)

**Cycle checked:** CVM 2027 (NTU Singapore, 9–11 Apr 2027); papers due 26 Oct 2026, passed.
**Source:** https://iccvm.org/2027/callPaper.htm

- Accepted full papers are revised and then published in a journal: IEEE TVCG, JCST or
  Computational Visual Media (CVMJ). Poster papers go to Springer proceedings.
- As checked on 2026-12-01: at most 14 pages including references; one supplementary file of at
  most 50 MB.
- Template, anonymity, AI policy, rebuttal and presentation: not retrieved.

**Multimedia venues.** Multimodal work on video, images, audio and 3D is also published at the
three venues below.

## ACM Multimedia (ACM MM)

**Cycle checked:** ACM MM 2026 (Rio de Janeiro, 10–14 Nov 2026): papers due 1 Apr 2026, passed.
ACM MM 2027 (Hong Kong, 8–12 Nov 2027) has a site but no call yet. **Sources:**
https://2026.acmmm.org/site/cfp-guidelines.html, https://2026.acmmm.org/site/author-instructions.html,
https://2026.acmmm.org/site/paper-presenters-guidelines.html, https://2027.acmmm.org/

- Main proceedings in the ACM Digital Library; final reviews and author responses are made public
  on OpenReview.
- OpenReview submission; every author needs a complete OpenReview profile. ACM double-column
  format, `\documentclass[sigconf,screen,review,anonymous]{acmart}` for review; a wrong template
  means desk rejection.
- As checked on 2026-12-01: 6 to 8 pages plus up to 2 pages of references only; papers outside
  that range may be desk rejected. Appendices go in the supplementary material.
- Double-blind: no "our previous work", and no identifying acknowledgments, grant numbers or links.
  An arXiv version is not prior publication.
- Supplementary: optional, at most 50 MB, due a week after the paper; videos must not identify
  the authors.
- AI: the call sets no rule on authors' AI use but forbids prompts, visible or hidden, aimed at
  AI reviewers.
- Rebuttal: optional, anonymous, on OpenReview, with no links to code, videos or other external
  material. Every submitting author reviews (up to four papers), and poor or late reviews can
  desk-reject the reviewer's own papers. At most 10 submissions per author across the technical,
  Brave New Ideas and dataset tracks; papers that are not multimedia or multimodal may be desk
  rejected.
- Presented on site, not hybrid: a proxy presenter must be approved and already registered;
  papers not presented may be removed from the proceedings.

## IEEE ICME (International Conference on Multimedia and Expo)

**Cycle checked:** ICME 2027 (Xiamen, 13–17 Jul 2027); **open**: papers due 30 Dec 2026 (time
zone not given). **Sources:** https://2027.ieeeicme.org/authors/call-for-papers,
https://2027.ieeeicme.org/authors/initial-author-instructions

- IEEE Xplore; submission through Microsoft CMT; the official ICME 2027 template (Word and LaTeX),
  a US Letter PDF with embedded fonts.
- As checked on 2026-12-01: at most 6 pages including references.
- Double-blind; remove identity from acknowledgments, supplements and linked sites. Preprint
  policy: not retrieved.
- Supplementary: one anonymised ZIP of at most 20 MB (demo videos allowed), referenced from the
  paper; reviewers need not read it.
- AI: IEEE's disclosure policy. Rebuttal by invitation only: one page, to the area chairs, with no
  new contributions or experiments.
- One author presents in person, registered at a non-student rate by 10 May 2027; a no-show can
  mean removal from the programme and from IEEE Xplore.

## IEEE TMM (Transactions on Multimedia)

**Cycle:** journal, submissions all year. **Source:**
https://signalprocessingsociety.org/publications-resources/information-tmm-authors

- IEEE Author Portal; IEEE Template Selector, double-column. Hybrid open access on IEEE Xplore.
- As checked on 2026-12-01: an initial regular paper is at most 10 pages including references,
  appendices and proofs; a revision at most 14, with appendices and proofs moved to supplemental
  material. Over-length charges apply beyond eight published pages.
- Single-anonymised review. Preprints identical to the submission may be posted (arXiv included)
  and must be listed at submission.
- Supplemental material: at most four double-column pages without the editor-in-chief's approval.
- AI: IEEE policy (acknowledgments). A conference paper of up to six pages may be extended into a
  TMM paper if it is cited and clearly extended.
