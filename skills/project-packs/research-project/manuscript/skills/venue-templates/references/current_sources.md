# Source and execution ledger

Reviewed **2026-10-01**, extended **2026-12-01**. These are dated snapshots, not a promise that
the next submission cycle has identical rules. This skill has no remote API client: its Python
helpers only read local templates/PDFs and invoke Poppler. Publisher and conference links are
human-facing documentation or template downloads, not submission endpoints.

## Journal sources

| Primary source | Verified scope and correction |
|---|---|
| [Nature initial submissions](https://www.nature.com/nature/for-authors/initial-submission), [formatting guide](https://www.nature.com/nature/for-authors/formatting-guide) | Format-flexible initial review within reason; referenced Article summary ideally at most 200 words; Methods in the main file after legends; separate funding statement. Published print lengths are not one universal submission cap. |
| [Elsevier LaTeX instructions](https://www.elsevier.com/researcher/author/policies-and-guidelines/latex-instructions), [CTAN elsarticle](https://ctan.org/pkg/elsarticle) | Official elsarticle 3.5 (2026-01-09). All three bundled `.tex` samples and three `.bst` files match this release; LPPL notices retained. Editorial Manager source files need a single folder level. Journal instructions select class and citation mode. |
| [TMLR author guide](https://jmlr.org/tmlr/author-guide.html), [submissions](https://jmlr.org/tmlr/submissions.html), [acceptance criteria](https://jmlr.org/tmlr/acceptance-criteria.html) (2026-12-01) | OpenReview, official style file, double-blind open review; length-dependent review timeline; claims-and-evidence acceptance criterion; no surveys from 2026-09-01. |
| [JMLR author information](https://www.jmlr.org/author-info.html), [format](https://www.jmlr.org/format/format.html) (2026-12-01) | Own submission system; `jmlr2e.sty` required; length thresholds for review time and justification; no simultaneous submission. |
| [TPAMI Author Information](https://www.computer.org/csdl/journal/tp) (2026-12-01) | IEEE Template Selector; single-anonymous by default; page limits include references and biographies, with over-length charges; appendices are supplemental. |

Discovery hubs were reviewed for their role, not treated as uniform formatting
rules: [IEEE templates](https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/authoring-tools-and-templates/tools-for-ieee-authors/ieee-article-templates/)
and [PNAS](https://www.pnas.org/author-center).

## Conference sources

| Primary source | Verified scope |
|---|---|
| [NeurIPS 2026 CFP](https://neurips.cc/Conferences/2026/CallForPapers), [Main Track Handbook](https://neurips.cc/Conferences/2026/MainTrackHandbook) | Initial main content 9 pages, camera-ready 10; references, technical appendices, and checklist excluded. Review omits acknowledgments. The official author ZIP provides `neurips_2026.sty` and `checklist.tex`; default submission mode is anonymous. No universal separately titled Broader Impacts section. |
| [NeurIPS 2026 E&D track](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets), [Position Paper track](https://neurips.cc/Conferences/2026/CallForPositionPapers), [Paper Checklist guide](https://neurips.cc/public/guides/PaperChecklist) (2026-12-01) | E&D follows the main track; Croissant required for datasets; hosting at submission; double-blind default. Position track: 9 pages, no checklist, required title and abstract wording. Checklist: 16 kit headings, mandatory. |
| [ICML 2026 author instructions](https://icml.cc/Conferences/2026/AuthorInstructions), [CFP](https://icml.cc/Conferences/2026/CallForPapers) | Initial 8 pages, final 9; references/appendices additional in the same PDF. Anonymous code branch freezes at deadline. No revised manuscript during author feedback. |
| [ICLR 2026 author guide](https://iclr.cc/Conferences/2026/AuthorGuide) | Initial 9 pages, discussion/camera-ready 10; references/appendices excluded. This is a 2026 snapshot, not a verified 2027 rule. |
| [CVPR 2026 author guidelines](https://cvpr.thecvf.com/Conferences/2026/AuthorGuidelines) | Initial 8 pages plus cited references; anonymous one-page rebuttal, no external links, new contributions/unrequested experimental results discouraged. |
| [CVPR 2027 CFP](https://cvpr.thecvf.com/Conferences/2027/CallForPapers) (2026-12-01) | Mandatory "LLM Usage Statement" section, outside the page limit. |
| [ECCV 2026](https://eccv.ecva.net/Conferences/2026/CallForPapers), [ICCV 2025](https://iccv.thecvf.com/Conferences/2025/AuthorGuidelines), [COLM 2026](https://colm.cc/Conferences/2026/CallForPapers) (2026-12-01) | Page limits, kits, rebuttal and dual-submission rules as summarised in `conferences_formatting.md`. |
| [ARR current CFP](https://aclrollingreview.org/cfp) | 8/4-page long/short content; required Limitations after the conclusion and outside that count. Reviews are not public simply because ARR uses OpenReview. Check current October 2026 service/capacity policy. |
| [CHI 2026 papers](https://chi2026.acm.org/authors/papers/), [publication formats](https://chi2026.acm.org/chi-publication-formats/), [review process](https://chi2026.acm.org/papers-review-process/) | Single-column anonymous `acmart` manuscript for review; current TAPS production. Do not use the old `sigchi` option. |
| [KDD 2026 research CFP](https://kdd2026.kdd.org/research-track-call-for-papers/) | Research track uses `sigconf,anonymous,review`; other tracks have their own instructions. Theory need not claim empirical state of the art. |

Robotics (CoRL, RSS, ICRA, IROS, RA-L, T-RO), speech and systems (Interspeech, ICASSP, MLSys)
and 3D vision, graphics and multimedia (SIGGRAPH, SIGGRAPH Asia, TOG, I3D, Eurographics/CGF with
Pacific Graphics, SGP, SCA and EGSR, 3DV, TVCG, IEEE VR and ISMAR, CVM, ACM MM, ICME, TMM)
sources checked on 2026-12-01 are listed in `robotics_venues.md`, `speech_systems_venues.md`
and `graphics_venues.md`, each with the cycle the page described.

Other families remain discovery links with no cached limits. The broken USENIX generic URL was
replaced with [USENIX conferences](https://www.usenix.org/conferences/security); EMNLP resolves
through [SIGDAT](https://sigdat.org/). AAAI, IJCAI, KDD, SIGIR and IEEE conference hubs were
checked; select the actual year's call before drafting.

## Tool and template execution

The maintained helpers require only Python's standard library. Poppler's
`pdffonts` table includes **all** font rows and an `emb` flag; a listed name alone
is not proof of embedding. Local `pdfinfo`/`pdffonts` execution checked both
embedded-font PDFs and an intentionally nonembedded Helvetica fixture.
The inspector still cannot certify point sizes, margins, reading order,
anonymity, or the manually supplied content-page boundary.

Native pdfLaTeX (TeX Live 2025), with shell escape disabled, compiled the bundled
`.tex` files on 2026-10-01. The NeurIPS wrapper used the actual 2026 author kit and a
synthetic bibliography fixture; it is not a paper ready to submit. Elsevier used
the current 3.5 class generated from upstream source. BibTeX separately exercised
all three bundled styles. Plain `elsarticle-num` does not supply author names
for `\citet`; the numeric-with-names and author-year styles do.

The Elsevier samples are unmodified upstream copies and repeat `fig1` on a table
and figure, producing a duplicate-label warning. Assign unique labels in the
working manuscript. Their empty graphical-abstract/highlight placeholders are
also examples, not completed content. Nonfatal epstopdf shell-escape warnings
are expected with no external conversion enabled.

## Verification boundaries

- Fresh [Science instructions](https://www.science.org/content/page/instructions-authors) could not be retrieved. Unverified fixed numerical limits were removed; retrieve current full instructions before submitting.
- The generic ACM/CHI hubs blocked automated access; official CHI and KDD 2026 instructions supplied the current `acmart` workflow evidence. On 2026-12-01 ACM TOG's own author-guidelines page also refused automated access, so `graphics_venues.md` relies on ACM and SIGGRAPH pages for TOG.
- Submission portals and real submission acceptance were not exercised. Source verification and local compilation are different evidence.
- All prose examples contain placeholders. They neither report executed experiments nor establish scientific validity, journal fit, or acceptance.
