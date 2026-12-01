# Journal Formatting Requirements

Journal requirements vary by journal, article type, and submission stage. Publisher-wide conventions are useful for discovery but do not replace the target journal's current Guide for Authors.

**Reviewed:** 2026-10-01; AI-journal entries added 2026-12-01.

## Verification Workflow

Before formatting:

1. identify the exact journal and article type;
2. open the journal's official author instructions;
3. determine whether the initial submission is format-flexible;
4. distinguish initial-submission rules from revised/final-production rules;
5. record length, abstract, display-item, data/code, reporting, and disclosure requirements; and
6. use the official template only when the journal requires or recommends it.

Do not apply rules from a flagship journal to every journal in the same publisher family.

## AI and ML Journals

Checked on the official pages on **2026-12-01**. Journals take submissions year-round, but their rules still change: read the journal's current author page before formatting.

### TMLR (Transactions on Machine Learning Research)

**Official sources:** https://jmlr.org/tmlr/author-guide.html, https://jmlr.org/tmlr/submissions.html, https://jmlr.org/tmlr/editorial-policies.html, https://jmlr.org/tmlr/acceptance-criteria.html

- Submitted on OpenReview; the official style file is at https://github.com/JmlrOrg/tmlr-style-file. Changing the style's formatting, font or layout can mean rejection without review.
- Double-blind, with open reviewing: submissions and reviews become public. Preprints are allowed if they do not link to a version with author names.
- No fixed length; length must be justified by content. Reviews are due within 2 weeks for submissions up to 12 pages of main content (before references) and 4 weeks beyond that, so a longer paper takes longer.
- Acceptance asks whether the claims are supported by accurate and convincing evidence, and whether some part of TMLR's audience would be interested; novelty is not a criterion. That makes TMLR a natural home for analysis papers and careful negative results.
- A Broader Impact statement is required when the work carries a significant risk of harm. Supplementary material up to 100 MB (PDF or ZIP), anonymised.
- Not accepted: expanded versions of conference papers, and (from 2026-09-01) survey papers.
- Conference route: papers with a J2C certification can be presented in the journal-to-conference track of NeurIPS, ICLR or ICML (https://neurips.cc/public/JournalToConference).

### JMLR (Journal of Machine Learning Research)

**Official sources:** https://www.jmlr.org/author-info.html, https://www.jmlr.org/format/format.html, https://www.jmlr.org/format/authors-guide.html

- Own submission system; the JMLR LaTeX style (`jmlr2e.sty`, https://github.com/JmlrOrg/jmlr-style-file) is required, and other formats are rejected without review.
- Submissions are not anonymised (the title page carries the corresponding author); a cover letter is required.
- As checked on 2026-12-01: papers over 35 pages take longer to review, and papers over 50 pages need a justification in the cover letter and may be desk rejected (counts include appendices); the abstract is at most 200 words. Re-read the author page before relying on these numbers.
- No simultaneous submission elsewhere. An extended conference paper must extend the published results substantively and attach the earlier paper.

### IEEE TPAMI (Transactions on Pattern Analysis and Machine Intelligence)

**Official sources:** https://www.computer.org/csdl/journal/tp (Author Information page), https://template-selector.ieee.org/

- Use the IEEE Template Selector; a template is required for journal submissions. ORCID is required for all IEEE publications.
- Single-anonymous review by default; double-anonymous review only on request, at the editor-in-chief's discretion.
- Page limits by article type include references and author biographies, and over-length pages are charged. As checked on 2026-12-01, a regular paper is 12 double-column pages, submissions may run to 18 subject to over-length charges, and the abstract is 100–200 words. Read the current limits and charges on the Author Information page before relying on them.
- All appendices count as supplemental material and go in separate files.
- A journal version of a conference paper must be a substantial revision; no submissions under review elsewhere, conference proceedings included.
- AI-generated content is disclosed in the acknowledgments (IEEE policy).

### Robotics, graphics and multimedia journals

- **IEEE RA-L and T-RO:** see `robotics_venues.md` (both have routes to present at ICRA or IROS).
- **ACM TOG, Computer Graphics Forum, IEEE TVCG, IEEE TMM:** see `graphics_venues.md`.

### Journals on publisher templates

Several AI journals use their publisher's generic template, so the publisher sections below apply:
IJCV and Machine Learning (Springer), Artificial Intelligence and Pattern Recognition (Elsevier,
`elsarticle`), IEEE Transactions titles (IEEE Template Selector), and ACM journals (`acmart`).
Always confirm in the journal's own Guide for Authors.

## Nature Portfolio

### Nature

**Official resources**

- Author hub: https://www.nature.com/nature/for-authors
- Initial submission: https://www.nature.com/nature/for-authors/initial-submission
- Formatting guide: https://www.nature.com/nature/for-authors/formatting-guide

Nature states that initial submissions are flexible in format within reason. Authors are encouraged to combine text and figures in one Word file or PDF for review. The formatting guide describes article formats and typical final print lengths; these are not a generic “five-page submission limit.”

For Articles, the formatting guide describes:

- a fully referenced summary paragraph, ideally no more than 200 words;
- typical final print lengths that differ by field; and
- detailed figure, reference, methods, and reporting requirements.

Use `assets/journals/nature_article.tex` only as a writing scaffold. It is not an official Nature class or a guarantee of compliance.

### Other Nature Portfolio journals

Open the exact journal's **Submission Guidelines**; for AI work this is usually Nature Machine Intelligence or Nature Communications. Some Nature Portfolio journals explicitly accept PDF, Word, or compiled TeX/LaTeX for a format-flexible initial submission, while others provide journal-specific structure and final-format instructions.

Do not assume that Nature, Nature Communications, Nature Machine Intelligence, Scientific Reports, and subject journals share one word limit or template.

## Science Family

**Official starting point**

- Science author instructions: https://www.science.org/content/page/instructions-authors

Resolve the exact journal and contribution type (Science, Science Advances, Science Robotics) before applying length, abstract, reference, or supplementary-material rules. Fresh Science author-page retrieval was blocked in the 2026-10-01 audit; this skill therefore does not assert a current Science word or reference limit.

No Science template is bundled in this skill. Use the official instructions and files provided by the target journal.

## IEEE

**Official resources**

- IEEE journal templates: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/authoring-tools-and-templates/tools-for-ieee-authors/ieee-article-templates
- IEEE Template Selector: https://template-selector.ieee.org/

Use the Template Selector to resolve the publication-specific Word or LaTeX package. Page limits, review layout, biographies, open-access declarations, and overlength charges vary by journal.

No IEEE template is bundled in this skill.

## ACM

**Official resources**

- ACM LaTeX preparation: https://authors.acm.org/proceedings/production-information/preparing-your-article-with-latex
- ACM journals submission process: https://authors.acm.org/journals/submission-process

ACM uses the `acmart` class with publication-specific options and the TAPS production workflow. The review format selected by a conference or journal may differ from the final TAPS output.

No ACM template is bundled. Use the official ACM Master Article Template and the target publication's instructions.

## Elsevier

**Official resource**

- LaTeX instructions: https://www.elsevier.com/researcher/author/policies-and-guidelines/latex-instructions

Elsevier documents the `elsarticle` class and provides separate CAS single- and double-column templates. The exact journal's Guide for Authors determines word limits, article structure, reference style, highlights, graphical abstracts, and whether PDF-only initial submission is accepted.

Bundled examples:

| File | Citation mode | Matching bibliography style |
|---|---|---|
| `assets/journals/elsarticle-template-num.tex` | numeric | `elsarticle-num.bst` |
| `assets/journals/elsarticle-template-num-names.tex` | numeric with author names | `elsarticle-num-names.bst` |
| `assets/journals/elsarticle-template-harv.tex` | author-year | `elsarticle-harv.bst` |

The six bundled Elsevier files match the official CTAN `elsarticle` 3.5 bundle (2026-01-09); their LPPL notices are preserved. `elsarticle-num-names.bst` supports author names with numeric citations; sorting and compression are separate natbib options. The plain numeric style does not provide author metadata for `\citet`; use the numeric-with-names style when textual author citations are required. The current upstream sample repeats the label `fig1` for a table and figure: assign unique labels in your working copy. The class itself is not bundled. Compile with the current class and target journal settings. Elsevier Editorial Manager requires source files at one folder level; confirm journal upload item types, and include a compiled PDF when permitted.

Official package: https://ctan.org/pkg/elsarticle

## Other Publisher Starting Points

| Publisher or journal | Official starting point | Key caution |
|---|---|---|
| Springer Nature journals (IJCV, Machine Learning) | Target journal's “Submission Guidelines” | Template and reference style vary by journal |
| PNAS | https://www.pnas.org/author-center | Check article type and current significance-statement rules |

## What to Extract From Author Instructions

### Manuscript structure

- article type and section order;
- structured or unstructured abstract;
- word, character, display-item, and reference limits;
- required methods, limitations, reporting, and availability sections; and
- title-page and contributor information.

### Files and formatting

- accepted initial manuscript format;
- whether figures are embedded or uploaded separately;
- official Word/LaTeX package;
- line numbering, page numbering, and spacing;
- figure dimensions, color mode, and resolution;
- editable table requirements; and
- source archive requirements after acceptance.

### Policy and declarations

- authorship and contributor roles;
- competing interests and funding;
- ethics approval and consent for studies with human participants;
- data, code, and materials availability;
- preprint and related-manuscript policy;
- reporting guideline/checklist; and
- use of generative AI or AI-assisted tools.

## Initial Submission Versus Production

Many journals accept a readable, format-flexible initial PDF and impose detailed house style only after revision or acceptance. Formatting a first submission to mimic the published two-column layout may add work without improving compliance.

Use this order:

1. satisfy the current initial-submission requirements;
2. preserve editable source and high-quality figures;
3. wait for journal-specific revision or production instructions; and
4. reformat only when requested or required.

## Bundled Asset Inventory

Only these journal-oriented assets are present:

- `assets/journals/nature_article.tex`
- `assets/journals/neurips_article.tex`
- three Elsevier `elsarticle` examples and their `.bst` files

If a template is not in this list, obtain it from the official source. Do not invent a relative asset path.

## Final Journal Checklist

- [ ] Exact journal and article type confirmed
- [ ] Official instructions checked and dated
- [ ] Initial versus revised/final rules distinguished
- [ ] Official template used if required
- [ ] Length and display-item limits checked
- [ ] Required reporting guideline and checklist included
- [ ] Ethics, consent, and disclosures complete
- [ ] Data/code/materials statements complete
- [ ] Figures and tables meet current technical requirements
- [ ] Source archive and PDF reviewed in the submission portal
