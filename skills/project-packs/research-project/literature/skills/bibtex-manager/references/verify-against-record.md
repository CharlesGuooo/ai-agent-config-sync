# Verify each entry against its record

An entry is citable when it resolves to a real record and says what that record says. Run this on
every entry before the paper cites it, and again before submission.

`validate_citations.py --check-dois` only asks whether a DOI is registered. A registered DOI can
belong to another paper, and most AI references have no DOI at all: arXiv preprints, NeurIPS,
ICML/PMLR, ICLR, JMLR and TMLR papers. `scripts/verify_entries.py` closes both gaps: it looks each
entry up by the strongest identifier it has and compares the entry with the record field by field.

## Run it

```bash
python scripts/verify_entries.py refs.bib
python scripts/verify_entries.py refs.bib --timeout 20
```

One JSON line per entry, in file order, on stdout; a count per verdict on stderr.

```json
{"key": "devlin2019", "id_type": "doi", "resolver": "crossref", "ok": true, "title_match": 1.0, "verdict": "verified", "reason": ""}
```

| Field | Meaning |
|---|---|
| `key` | the entry's citation key |
| `id_type` | what the entry was looked up by: `doi`, `acl`, `arxiv`, `dblp`, `openreview`, or `title` |
| `resolver` | the service whose answer decided the line (`crossref`, `datacite`, `doi.org`, `acl`, `arxiv`, `dblp`, `openreview`, `s2`, `openalex`), or null when none answered |
| `ok` | true when a record was retrieved and identity holds (below): the entry denotes that record's paper |
| `title_match` | Jaccard similarity of the entry's and the record's normalised title tokens, or null when no record was retrieved |
| `verdict` | `verified`, `check`, `needs-fix`, `unverifiable` or `inconclusive` |
| `reason` | what differed, what could not be asked, or a note; empty when there is nothing to say |

Exit status: 0 when every entry is verified, 1 when any needs fixing, 3 when the rest need a human
(check, unverifiable, inconclusive), 2 when the file has no entries.

If the project keeps a ledger of its sources, record each line there as it comes: the key, the
resolver, `ok` and `title_match`. A line that is not `verified` stays in the ledger with its reason;
deleting it only means the next pass proposes the same reference again.

## Routing

The strongest identifier in the entry decides the route, in this order:

| The entry has | Looked up at | Notes |
|---|---|---|
| a DOI (`doi`, or a doi.org `url`) | Crossref, then DataCite, then doi.org without following redirects | arXiv DOIs (`10.48550/...`) go straight to DataCite |
| an ACL Anthology `url` | `https://aclanthology.org/{id}.bib` | |
| an arXiv ID (`eprint` with `archiveprefix = {arXiv}`, an arxiv.org `url`, `arXiv:` in `journal`) | `export.arxiv.org`, one request per three seconds | a pinned `vN` is checked, then the latest version is read for withdrawal |
| a DBLP key (`DBLP:` citation key, or a dblp.org `biburl`) | `sparql.dblp.org` | DBLP's search API is behind a bot wall |
| an OpenReview forum `url` | API v2 through openreview-py, only with `OPENREVIEW_USERNAME` and `OPENREVIEW_PASSWORD` set | otherwise `unverifiable`, reason "OpenReview not reached" |
| none of these | title and first author through Semantic Scholar (`S2_API_KEY` when set), then OpenAlex (`OPENALEX_API_KEY` when set) | |

## Identity

Two records are the same paper when **the first authors' surnames are equal and the title Jaccard
similarity is at least 0.90**. Titles are normalised first: LaTeX markup, braces and accents are
removed, case is folded, punctuation splits words, and the words a, an, the, in, of, for, on, to,
and, with, by, et, al are dropped. Surnames are compared on their last word, folded, so
`van der Waals, J.` matches `J. van der Waals`, `Kaiser, {\L}ukasz` matches `Łukasz Kaiser`, and a
DBLP homonym number (`Wei Li 0001`) is ignored. A name whose words are the same in another order
(`Zhang Wei`, `Wei Zhang`) also counts as the same person.

When the record came from the entry's own identifier, a failed identity is itself the finding: the
identifier points at another paper, or the entry's title or first author is wrong. When the record
came from a title search, only candidates that pass identity are considered at all.

## The field comparison

Severity follows a reference verifier's three tiers: what must change, what a human should look
at, and what does not matter.

**`needs-fix`: the entry is wrong as written.**

| Finding | Typical cause |
|---|---|
| The identifier resolves to a different paper (identity fails on a DOI, arXiv ID, ACL ID, DBLP key or forum) | a DOI or ID copied from a neighbouring paper. In one 35-reference audit the verifier's authors report, 7 of the 9 errors were this kind: a real DOI on the wrong paper |
| The first author differs, or authors are out of order | an author list typed from memory |
| Authors are missing (fewer than the record, with no `and others`) | a long author list cut short |
| Extra authors (more than the record) | names invented or merged from another paper |
| Core title words differ (`title_match` below 0.90) | a remembered title, or another version's title |
| The identifier does not exist (DOI unknown to Crossref, DataCite and doi.org; an arXiv ID or version with no record; an unknown ACL ID or DBLP key) | a typo, or a fabricated reference |
| Pages differ by 5 or more | pages from another paper or version |
| The entry has an identifier but no title or no authors | an unfinished entry |

**`check`: the entry may be right, and a human decides.**

| Finding | Typical cause |
|---|---|
| The year differs from the record's | an online-first or arXiv year against the venue year |
| Pages differ by 1 to 4 | front matter or a different printing |
| The arXiv record names a published version while the entry cites the preprint | an archival version exists; see `references/versions-and-artifacts.md` |
| arXiv shows the paper withdrawn, or OpenReview lists the submission withdrawn or desk-rejected | the work was pulled; it must not be cited as support |
| The DOI is registered with another agency, so its metadata was not compared | a DOI outside Crossref and DataCite |

**Not compared, because it does not matter:** capitalisation, punctuation, abbreviated venue
names, initials against full given names, and `and others` when the style asks for it.

## The five verdicts, and what to do with each

| Verdict | Meaning | Do |
|---|---|---|
| `verified` | identity holds and nothing differs | cite it. A note in `reason` (an unpinned arXiv version, say) is information, not a defect |
| `check` | identity holds, or the DOI exists, but something needs a judgement | read the reason, decide, and record the decision |
| `needs-fix` | the entry is wrong or the identifier is | correct the entry from the record, never from memory, and re-run |
| `unverifiable` | no source holds a matching record, or a source could not be reached for a reason that retrying will not cure ("OpenReview not reached") | do not cite it as support until a record is found; record the gap in the search boundary |
| `inconclusive` | a request timed out, was throttled (429) or failed (5xx), or the answer was unusable | re-run later. It says nothing about the entry |

**An inconclusive line is never evidence of fabrication.** Network failures, rate limits and
server errors happen to real papers. Do not delete, rewrite or downgrade an entry because of one;
do not mark it verified either.

**A reference that cannot be confirmed does not go into the paper as support.** If the claim
needs a citation, find a paper that resolves, or remove the claim.

## Authors come from the record

Write author names from the retrieved record, never from recall. Memory produces plausible names,
not the paper's: carry the record's author list into your notes along with the year and the
identifier, so nothing has to be filled in from memory later.

Before the bibliography is called finished, every entry passes an author-integrity check:

- the complete, ordered author list comes from a structured record (Crossref, DataCite, arXiv, the
  ACL Anthology or the venue's BibTeX, DBLP), never from a display citation, an "et al." string or
  a list of surnames;
- each personal author has a family name and a given name or initials, in the order the record
  gives; a consortium or institution is one braced author (`{OpenAI}`);
- when any author lacks a family or given name, refetch the record; do not hand the file over as
  finished while a list is incomplete;
- `and others` only where the venue's style requires truncation, never to hide an unread list.

## Does the paper support the sentence?

A verified entry is a real paper; whether it supports the sentence that cites it is a separate
check. Grade each citation of a claim with the smallest grade you can defend:

| Grade | Meaning | Fit for |
|---|---|---|
| strong | the paper directly tests the same relationship, in a comparable setting | a claim that rests on it |
| partial | it supports one component, or a narrower setting | a claim worded as narrowly as the evidence |
| background | it establishes context or a prior observation | introduction and related work |
| contradictory or limiting | it conflicts with the claim or narrows it | discussion and limitations; never as support |
| metadata-only | only the title or metadata suggest relevance; the abstract or paper was not read | screening; never cited as support |

Read at least the abstract, and for a strong grade the relevant section, of the version you cite
(the arXiv `vN`, or the venue version). A survey is context, not primary evidence for an
experimental claim when the primary paper is available. A short note per graded citation keeps the
judgement checkable:

```text
Claim: <the sentence as written>
Paper: <first author, year, title, venue, identifier with version>
Grade: <strong | partial | background | contradictory or limiting | metadata-only>
Read: <abstract | section 4.2 | full text>
Why: <why the result does or does not support this exact claim>
```

## Limits

- Identity can be fooled by two papers with nearly the same title and first-author surname, such as
  a workshop paper and its conference version. When the venue matters, read the record.
- Title search covers what Semantic Scholar and OpenAlex index; `unverifiable` can mean "outside
  both indexes" as well as "does not exist".
- The script never judges claim support; that is the grading above.
- It reads only public records, plus OpenReview through the credentials you set.

## Sources

- The field matrix, severity tiers and verdicts are re-expressed from nature-ref-verifier,
  Yuan1z0825/nature-skills `skills/nature-ref-verifier` (Apache-2.0); its CNKI, Wanfang, IEEE
  old-DOI and Chinese-name rows, its Zotero write-back instructions and its emoji verdicts were
  dropped, and the arXiv, ACL, DBLP and OpenReview routes were added here.
- The identity rule (equal surnames and title Jaccard of at least 0.90) is from nature-academic-search,
  Yuan1z0825/nature-skills `skills/nature-academic-search/references/dedup-engine.md` (Apache-2.0).
- The support grades and the author-integrity check are adapted from nature-citation,
  Yuan1z0825/nature-skills `skills/nature-citation` (Apache-2.0), without its journal scope or its
  export formats.
- The rule that author names come from the retrieved record is adapted from the literature-review
  skill in HughYau/AcademicForge `skills/claude-science/literature-review` (Apache-2.0).
