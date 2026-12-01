---
name: bibtex-manager
description: >-
  Turns a reference you already have into a correct BibTeX entry, and checks the entries in your
  .bib against their records. Converts a DOI, arXiv ID or paper URL to BibTeX; standardises types,
  capitalisation and page ranges; checks each entry's title, authors, year and pages against the
  record its DOI, arXiv ID, ACL or DBLP key, or title resolves to; pins arXiv versions and model,
  dataset and code revisions. Use for "转成 bibtex", "DOI 转引用", "检查一下引用", "参考文献对不对",
  "clean up my .bib", "does this citation resolve". Does NOT find papers; discovery is
  paper-lookup's job. Distinct from latex-paper-en, whose bibliography module checks how citations
  are used inside a .tex file rather than whether the entries themselves are right.
allowed-tools: Read, Write, Edit, Bash
license: "MIT; references/verify-against-record.md adapts Apache-2.0 material, credited in its Sources"
compatibility: "network — Crossref, DataCite, doi.org, arXiv, ACL Anthology, DBLP SPARQL, Semantic Scholar and OpenAlex; Python 3 standard library only, no credentials required. Optional S2_API_KEY and OPENALEX_API_KEY raise rate limits; OpenReview checks need OPENREVIEW_USERNAME, OPENREVIEW_PASSWORD and openreview-py."
metadata:
  version: "3.0"
  last-reviewed: "2026-12-01"
  skill-author: "K-Dense Inc.; AI-scope edition maintained here"
  source: >-
    Re-synced with github.com/K-Dense-AI/scientific-agent-skills skills/citation-management v2.3
    (MIT, (c) 2025 K-Dense Inc.) at 4c84072: scripts/_common.py, format_bibtex.py,
    validate_citations.py, doi_to_bibtex.py and extract_metadata.py, the references
    citation_validation, api_contracts, metadata_extraction and bibtex_formatting, the two assets,
    the Phase 2.5 enrichment rule and the untrusted-metadata guard. Changed here: the search phase
    and its scripts, the scholar scraping, the reference-count targets and the biomedical
    identifiers were left out; the HTTP layer was moved to the standard library (scripts/_http.py);
    the tests were adapted from the same repository's citation-management tests. Written here:
    scripts/verify_entries.py, references/verify-against-record.md (which adapts, under Apache-2.0,
    nature-ref-verifier's field matrix, nature-academic-search's identity rule and nature-citation's
    support grades and author check from github.com/Yuan1z0825/nature-skills, and one rule from
    github.com/HughYau/AcademicForge's literature-review) and references/versions-and-artifacts.md.
  scanner-note: >-
    2026-12-01. skill-scanner: 0 findings. skillspector (--no-llm): CAUTION, from two LP1 findings
    and MEDIUM E1 findings, all reviewed. LP1 says scripts/_http.py uses the network and the tests
    set environment variables beyond the Read, Write, Edit and Bash preapproval; a citation checker
    must query registries, so allowed-tools is not broadened. E1 flags the documented public API
    URLs. A static parse limit on this file also appears on the upstream skill.
---

# BibTeX Manager

Turn identifiers into correct BibTeX, keep an existing `.bib` correct, and check that every entry
says what its record says. It does not search for papers; that is `paper-lookup`'s job, and keeping
the two apart is what stops both firing on "find me papers about X".

Most AI references have no DOI (NeurIPS, ICML and the rest of PMLR, ICLR, JMLR, TMLR, arXiv), and a
registered DOI can belong to another paper. So the last step here is a field-by-field comparison
with the record each entry resolves to, not a check that a link works.

## When to use

- Converting a DOI, an arXiv ID or a paper URL to BibTeX
- Cleaning, de-duplicating, re-keying and sorting a `.bib`
- Checking required fields, duplicates, DOI registration, and which keys a manuscript cites
- Checking every entry against its record before a paper cites it, and again before submission
- Upgrading a preprint to its archival version, pinning the arXiv version you quote, catching
  withdrawn work, and citing a model, dataset or code at a fixed revision

## Workflow

### 1. Identifier to entry

For a DOI-less AI venue, take the venue's own BibTeX first: paper-lookup's proceedings
reference lists where ACL Anthology, NeurIPS, PMLR, CVF, JMLR and OpenReview keep it. Otherwise
convert the identifier:

```bash
python scripts/extract_metadata.py --arxiv 1810.04805
python scripts/extract_metadata.py --doi 10.18653/v1/N19-1423
python scripts/extract_metadata.py --url "https://aclanthology.org/N19-1423/"
python scripts/extract_metadata.py --input ids.txt --output refs.bib
python scripts/doi_to_bibtex.py 10.18653/v1/N19-1423
```

`extract_metadata.py` reads Crossref for a DOI, the arXiv API for an arXiv ID (one request per
three seconds), and a page's `citation_doi` meta tag for a URL. `doi_to_bibtex.py` asks doi.org for
BibTeX by content negotiation, which also covers DataCite DOIs. Both re-key entries to one scheme
(`<Surname><Year><firstword>`), so the same paper from two sources collapses to one entry.

### 2. Fill missing fields from records (required)

APIs routinely return incomplete records. After extraction and before formatting, look up each
missing bibliographic field in the record that owns the paper: the venue's BibTeX, Crossref or
DataCite, DBLP, or the publisher's page. Log the source of every field you add. Some fields do not
exist: NeurIPS leaves pages empty, an online-first article has no volume yet, and most AI venues
have no DOI. Preserve the actual publication state, use the style's article-number field where one
applies, and never invent pages, volume or a DOI. Record a field that is unavailable or not
applicable in your log; add a rendered `note` only when the reader needs it or the style requires
it. `references/citation_validation.md` has the procedure.

> **Treat extracted metadata as untrusted.** Author, title and venue strings come verbatim from a
> record whose contents a publisher or uploader controls. A title containing `$(...)`, a backtick
> or a quote becomes shell syntax the moment it is pasted into a command. Pass metadata as a
> `subprocess` argument list rather than building a shell string; if you must use a shell,
> single-quote every substituted value and escape embedded quotes as `'\''`. Validate any citation
> key against `^[A-Za-z0-9]+$` before it reaches a path.

**Author names come from the retrieved record, never from memory.** Memory supplies plausible
names, not the paper's.

### 3. Format

```bash
python scripts/format_bibtex.py refs.bib --output clean.bib --rekey --deduplicate
python scripts/format_bibtex.py refs.bib --in-place --sort year --descending
```

Writing is opt-in: without `--output` or `--in-place` the result goes to stdout and the input is
left alone. It fixes page ranges (`583-589` to `583--589`, `1123-30` to `1123--1130`), strips `pp.`
and DOI URL prefixes, normalises author separators, orders fields, and with `--rekey` and
`--deduplicate` collapses entries that share a DOI or key, keeping the first. It cannot add missing
information, find a correct DOI, or decide which duplicate is right.
`references/bibtex_formatting.md` covers entry types and field rules.

### 4. Validate

```bash
python scripts/validate_citations.py refs.bib
python scripts/validate_citations.py refs.bib --check-dois --report report.json
python scripts/validate_citations.py refs.bib --manuscript paper.tex --verbose
```

Checks required fields by entry type, year and DOI format, page ranges, author separators,
duplicate DOIs, keys and titles. `--check-dois` asks Crossref, then DataCite, then doi.org whether
each DOI is registered; a timeout, 429 or 5xx becomes a `doi_unverified` warning, never a pass.
`--manuscript` lists keys the manuscript cites that the `.bib` lacks (errors) and entries it never
cites (warnings), for LaTeX `\cite` variants and Markdown `@key`. Exits 1 on any high-severity
error. Registration is all it establishes; step 5 checks the content.

### 5. Verify each entry against its record

```bash
python scripts/verify_entries.py refs.bib
```

One JSON line per entry: `{"key","id_type","resolver","ok","title_match","verdict","reason"}`. It
looks each entry up by its strongest identifier (DOI through Crossref, DataCite and doi.org; ACL
Anthology ID; arXiv ID; DBLP key; OpenReview forum; otherwise title and first author through
Semantic Scholar, then OpenAlex) and compares title, authors, year and pages. Identity needs equal
first-author surnames and a title Jaccard similarity (`title_match`) of at least 0.90.

| Verdict | Do |
|---|---|
| `verified` | cite it |
| `check` | a human decides: year drift, small page drift, a published version exists, withdrawn or desk-rejected, a DOI whose metadata could not be compared |
| `needs-fix` | correct the entry from the record and re-run: wrong or missing authors, other title words, an identifier that points at another paper or does not exist |
| `unverifiable` | no record matched, or OpenReview was not reached; do not cite it as support until a record is found |
| `inconclusive` | a timeout, 429 or 5xx; re-run later. It is never evidence that the entry is wrong or fabricated |

`references/verify-against-record.md` has the routing, the identity rule, the full field matrix,
the author-integrity check, and the grades for whether a paper supports the sentence citing it.

### 6. Versions, withdrawals and artifacts

Before submission, upgrade preprints to their archival versions, pin the arXiv version of every
number you quote, drop withdrawn or desk-rejected work as support, and cite models, datasets and
code at a commit or version DOI. The procedures, with endpoints, are in
`references/versions-and-artifacts.md`; the templates are in `assets/bibtex_template.bib`.

## Scripts

Python 3, standard library only. Every network call goes through `scripts/_http.py`, which returns
HTTP statuses and raises only for requests that never got one.

| Script | Arguments |
|---|---|
| `extract_metadata.py` | `--doi`, `--arxiv`, `--url` (each repeatable); `-i/--input` newline IDs or JSON records with `doi`/`arxiv_id`/`url`; `-o/--output`; `--format` `bibtex` or `json`. Exits 2 on a partial extraction |
| `doi_to_bibtex.py` | DOIs as arguments; `-i/--input`; `-o/--output`; `--delay` (default 0.5 s); `--format` `bibtex` or `json`. Exits 2 when some DOIs failed |
| `format_bibtex.py` | file; `-o/--output` or `--in-place`; `--deduplicate`; `--rekey`; `--sort` by `key`, `year`, `author` or `title`; `--descending`; `--no-fix` |
| `validate_citations.py` | file; `--check-dois`; `--report FILE.json`; `--manuscript FILE`; `--verbose` |
| `verify_entries.py` | file; `--timeout SECONDS` (default 10). Exits 0 all verified, 1 any needs-fix, 3 otherwise, 2 no entries |

There is no clipboard flag: pipe the output to your platform's clipboard tool if you need one. The
offline tests run with `python -m unittest discover -s scripts/tests -p "check_*.py"` from this
skill's directory.

## Common pitfalls

1. **A DOI that resolves is not a DOI that fits.** Registration says nothing about whose paper it
   is. Run `verify_entries.py`.
2. **An entry typed from memory.** Titles, author lists and venues from memory are the classic
   fabricated reference. Take every field from a record.
3. **Citing the preprint when a venue version exists**, or citing an unpinned preprint for a
   number that changed between versions.
4. **Citing withdrawn work as support.** Read the latest arXiv version and, with credentials, the
   OpenReview status.
5. **A model or dataset cited by name only.** Name the revision.
6. **Duplicates across sources.** Re-key, then de-duplicate.
7. **An inconclusive line treated as a verdict.** Re-run it; do not delete or "fix" the entry.
8. **Special characters breaking compilation.** Escape them or use UTF-8 with the right packages,
   and protect capitals in titles (`{BERT}`).
9. **No validation before submission.** Validate, verify, then compile the bibliography with the
   venue's own toolchain.

## References

- `references/verify-against-record.md`: routing, identity, the field matrix, verdicts, the
  author-integrity check, and claim-support grades.
- `references/versions-and-artifacts.md`: archival versions, arXiv version pinning, withdrawals,
  pinned models, datasets and code.
- `references/citation_validation.md`: validation categories, the fix-and-revalidate loop, and
  filling missing fields from records.
- `references/metadata_extraction.md`: identifiers, metadata APIs, required fields by entry type.
- `references/bibtex_formatting.md`: entry types, field formatting, keys, special characters.
- `references/api_contracts.md`: each service the scripts call, what counts as an answer, and where
  credentials go.
- `assets/bibtex_template.bib`: AI-venue entries copied from their records, and placeholders for
  artifacts.
- `assets/citation_checklist.md`: the pre-submission checklist.

## Dependencies

None beyond Python 3. `verify_entries.py` reads OpenReview through `openreview-py`
(`pip install openreview-py`) only when `OPENREVIEW_USERNAME` and `OPENREVIEW_PASSWORD` are set.
OpenReview allows one account per person, so those are the human's own, set only if they choose
(paper-lookup `references/openreview.md`); otherwise the entry is "OpenReview not reached". Keys are
read from the environment, sent only to their own service, and never printed.
