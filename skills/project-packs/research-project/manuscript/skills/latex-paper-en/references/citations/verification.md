# Citation Verification Guide

## Table of Contents
- [AI Citation Error Warning](#ai-citation-error-warning)
- [6-Step Verification Workflow](#6-step-verification-workflow)
- [Independent Verification Pass](#independent-verification-pass)
- [API-Based Verification](#api-based-verification)
- [Citation Rules Quick Reference](#citation-rules-quick-reference)

## AI Citation Error Warning

**WARNING: references written from a language model's memory are often wrong or invented; published audits report high, model-dependent error rates.** Hallucinated references — papers that don't exist, wrong authors, incorrect years, fabricated DOIs — are a serious form of academic misconduct.

**The Golden Rule**: NEVER generate BibTeX entries from memory. ALWAYS fetch programmatically.

| Action | Correct | Wrong |
|--------|---------|-------|
| Adding a citation | Search API → verify → fetch BibTeX | Write BibTeX from memory |
| Uncertain about a paper | Mark as `[CITATION NEEDED]` | Guess the reference |
| Can't find exact paper | Note: "placeholder — verify" | Invent similar-sounding paper |

## 6-Step Verification Workflow

- [ ] **Step 1**: Search with the project's literature tools (`paper-lookup` in `~/research-project/literature/`) or the Semantic Scholar, arXiv, DBLP or Crossref APIs
- [ ] **Step 2**: Verify paper exists in 2+ sources (Semantic Scholar + arXiv/CrossRef)
- [ ] **Step 3**: Retrieve BibTeX via DOI (programmatically, not from memory)
- [ ] **Step 4**: Verify the claim you're citing actually appears in the paper
- [ ] **Step 5**: Add verified BibTeX to bibliography
- [ ] **Step 6**: If ANY step fails → mark as placeholder, inform user

## Verification Layers

Keep these layers separate in user-facing output:

1. **Entry format valid** — the BibTeX/BibLaTeX entry parses and has required
   fields.
2. **Canonical metadata exists** — DOI, arXiv, publisher landing page, or
   trusted index metadata confirms the paper identity.
3. **Claim support verified** — the cited paper actually supports the
   manuscript sentence or paragraph.

A local citation key, `.bib` match, DOI, or metadata hit is not enough to claim
Layer 3. When Layer 3 is not checked, write `CITATION_SUPPORT_NEEDED` or tell
the author that claim-level support remains unverified.

## Independent Verification Pass

A check run in the same context that wrote the citations consults the same memory
that produced them, so it tends to confirm its own mistakes. Check by retrieval,
and as independently as the session allows. `bibtex-manager` (in
`~/research-project/literature/`) checks each `.bib` entry against its record;
this pass checks the sentences that cite them.

**When.** Every full or multi-section draft and anything about to be submitted,
and any shorter draft that carries three or more citations.

**How independent** (state which applied in the delivery note):

1. **A fresh agent.** If the session can start a subagent with a clean context, give
   it only the drafted prose with its citation marks and the reference list, not
   the drafting conversation, and have it check every entry by retrieval. Preferred.
2. **The same agent, by retrieval.** Rebuild every entry from what the search
   returns now, never from memory, and check each citing sentence against it.
   Weaker; say so.
3. **No retrieval available.** Cite only references the author supplied, only at
   citation level, add none, and say that the citations were not independently
   verified.

**Per entry.**

- Search with more than one query form: the exact title; the first author with key
  terms and year; the key terms alone. Compare title, authors, year and venue with
  what comes back.
- A failed search is not a missing paper. Errors, timeouts, rate limits, or every
  query coming back empty at once mean the search failed: the entry is
  `INCONCLUSIVE`, never `NOT_FOUND`.
- Check the citing sentence against the level of source you hold. "X et al.
  studied Y" needs only a matching record. A number, a method detail or a
  limitation of theirs needs their text.

| Status | Means | Do |
|--------|-------|----|
| `VERIFIED` | Record found, metadata match, sentence at the right level | Keep |
| `METADATA_MISMATCH` | The work exists, but authors, year or venue differ | Correct the entry from the record; if the sources disagree with each other, hold it for the author |
| `NOT_FOUND` | The searches ran normally and none found it | Remove the citation and the claim resting on it, or replace it with a real source found by search |
| `OVERCLAIM` | Real work, but the sentence says more than the source you hold supports | Rewrite the sentence down to what the source supports |
| `INCONCLUSIVE` | The search itself failed | Retry; if it keeps failing, hold the entry and tell the author. Never mark it verified, never delete it |

**Done** when no entry is left as `NOT_FOUND`, `METADATA_MISMATCH` or `OVERCLAIM`.
Entries held for the author are listed in the delivery note. Fix only the
sentences affected, then check them again.

**Limits.** The pass catches invented references, wrong metadata and record-only
sources quoted as if read in full. It cannot tell whether a real paper's finding
is itself right, and it does not catch invented numbers or details outside the
citations.

## API-Based Verification

### Search with Semantic Scholar

```python
from semanticscholar import SemanticScholar

sch = SemanticScholar()
results = sch.search_paper("attention mechanism transformers", limit=5)
for paper in results:
    print(f"{paper.title} - {paper.paperId}")
    print(f"  DOI: {paper.externalIds.get('DOI', 'N/A')}")
```

### Retrieve BibTeX via DOI

```python
import requests

def doi_to_bibtex(doi: str) -> str:
    """Get verified BibTeX from DOI via CrossRef."""
    response = requests.get(
        f"https://doi.org/{doi}",
        headers={"Accept": "application/x-bibtex"}
    )
    response.raise_for_status()
    return response.text

# Example
bibtex = doi_to_bibtex("10.48550/arXiv.1706.03762")
print(bibtex)
```

### Verify via arXiv

```python
import requests
import xml.etree.ElementTree as ET

def search_arxiv(query: str, max_results: int = 5):
    """Search arXiv for papers."""
    url = f"https://export.arxiv.org/api/query?search_query=all:{query}&max_results={max_results}"
    response = requests.get(url)
    root = ET.fromstring(response.text)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall("atom:entry", ns):
        title = entry.find("atom:title", ns).text.strip()
        arxiv_id = entry.find("atom:id", ns).text.strip().split("/")[-1]
        print(f"{title} [arXiv:{arxiv_id}]")
```

## Citation Rules Quick Reference

| Situation | Action |
|-----------|--------|
| Found paper, got DOI, fetched BibTeX | Use the citation |
| Found paper, no DOI | Use arXiv BibTeX or manual entry from paper |
| Paper exists but can't fetch BibTeX | Mark placeholder, inform user |
| Uncertain if paper exists | Mark `[CITATION NEEDED]`, inform user |
| "I think there's a paper about X" | **NEVER cite** — search first or mark placeholder |
| Citation key exists but claim support is unknown | Keep the key, mark `CITATION_SUPPORT_NEEDED` |

## Placeholder Format

When you cannot verify a citation:

```latex
% EXPLICIT PLACEHOLDER - requires human verification
\cite{PLACEHOLDER_author2024_verify_this}  % TODO: Verify this citation exists
```

**Always tell the user**: "I've marked [X] citations as placeholders that need verification."

## API References

- [Semantic Scholar API](https://api.semanticscholar.org/api-docs/)
- [CrossRef API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)
- [arXiv API](https://info.arxiv.org/help/api/basics.html)

