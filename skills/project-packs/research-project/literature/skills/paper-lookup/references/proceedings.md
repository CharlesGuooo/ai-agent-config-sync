# Official BibTeX from AI venues

NeurIPS, ICML (PMLR), ICLR, JMLR and TMLR papers have no DOI, so Crossref and doi.org cannot give
their BibTeX. Take the entry from the venue that published the paper; it is the record a reviewer
will check against. A BibTeX entry typed from memory, or copied from a search engine's "cite"
button, is how wrong volumes, missing authors and the wrong venue get in.

| Venue | Where the official BibTeX is | Checked 2026-12-01 |
|---|---|---|
| ACL Anthology (ACL, EMNLP, NAACL, EACL, TACL, CL, Findings, workshops) | `https://aclanthology.org/{id}.bib`. IDs look like `2023.acl-long.1` or, before 2020, `N19-1423`. Also via the DOI `10.18653/v1/{id}` | `N19-1423.bib`: 200, `@inproceedings` with all four authors, `pages = "4171--4186"`, `doi` |
| NeurIPS | `https://proceedings.neurips.cc/paper_files/paper/{year}/file/{hash}-Bibtex.bib`; the hash is in the paper page's URL | 2017 "Attention is All you Need": 200, `booktitle = {Advances in Neural Information Processing Systems}`, `volume = {30}`, `pages = {}` left empty |
| PMLR (ICML, AISTATS, COLT, CoRL, L4DC, ...) | Embedded in the paper page `https://proceedings.mlr.press/v{volume}/{key}.html`, in the `<code id="bibtex">` block. There is no `.bib` file beside it (the guessed path returned 404) | `v139/radford21a`: `@InProceedings{pmlr-v139-radford21a, ...}` with `volume = {139}`, `series = {Proceedings of Machine Learning Research}`, `pages = {8748--8763}` |
| CVF Open Access (CVPR, ICCV, WACV) | Embedded in the paper's HTML page under `openaccess.thecvf.com`, in `<div class="bibref">`, with `<br>` line breaks to remove | CVPR 2016 ResNet: `@InProceedings{He_2016_CVPR, ...}` |
| JMLR | `https://jmlr.org/papers/v{volume}/{id}.bib` | `v21/20-074.bib`: 200, `@article` with `number = {140}` |
| ICLR, TMLR, COLM, workshops on OpenReview | The submission's `_bibtex` content field (`references/openreview.md`), which needs an authenticated read | not re-checked: anonymous reads are challenged |
| ECCV, IEEE venues (ICRA, IROS, ICASSP, RA-L, T-RO, TPAMI), AAAI, IJCAI, Interspeech, RSS | These have DOIs: resolve through Crossref, or `doi.org` with `Accept: application/x-bibtex` (bibtex-manager's `doi_to_bibtex.py`) | DOI prefixes seen in Crossref on 2026-11-30: AAAI `10.1609`, IJCAI `10.24963`, Interspeech `10.21437`, RSS `10.15607` |

## Rules

- **Cite the version you read.** When both an arXiv preprint and a venue version exist, the venue
  entry is the citation; keep the arXiv ID in `eprint` only if you quote something that is only in
  the preprint. Finding the venue version is in `references/dblp.md` and
  `references/semantic-scholar.md`.
- **Official entries are still third-party text.** Strip HTML, check braces balance, and never paste
  a fetched entry into a shell command.
- **Do not repair an official entry from memory.** If a field is wrong or empty (NeurIPS leaves
  `pages` empty), leave it empty or take it from another record, and say which.
- **Scraping a page for its BibTeX block is reading one public page**, not crawling. One request per
  paper, paced like any other call.
