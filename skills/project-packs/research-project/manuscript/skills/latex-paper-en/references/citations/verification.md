# Citation Verification Guide

## Table of Contents
- [AI Citation Error Warning](#ai-citation-error-warning)
- [6-Step Verification Workflow](#6-step-verification-workflow)
- [Checking the citing sentences](#checking-the-citing-sentences)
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

## Checking the citing sentences

Whatever drafted the citations remembers them the same way when asked to check them, so a check
counts only when it rests on what was retrieved now and on the source text actually held. Two
steps, in this order.

**1. Is each entry real and correct?** That is `bibtex-manager`'s job (in
`~/research-project/literature/`): run its `scripts/verify_entries.py` on the `.bib`. Only entries
it marks `verified` may be cited. Correct `check` and `needs-fix` entries from the record it shows.
`inconclusive` means the lookup failed (a timeout, a rate limit), not that the paper is missing:
retry it, and never delete a reference for it.

**2. Does each citing sentence stay within what you hold of its source?** Grade the support with the
scale `bibtex-manager` uses:

| Support | What you hold | What the sentence may say |
|---|---|---|
| strong | the passage in the source's text that states it | the claim, its number, its method detail |
| partial | text that states part of it | only that part |
| background | the source is about the topic, not this claim | "see X for Y", never "X shows Y" |
| contradictory / limiting | text that cuts against it | cite it as the counterpoint, or drop the sentence |
| metadata-only | the record, not the text | "X studied Y", nothing more |

A sentence that says more than its grade allows is lowered to what the grade allows, or gets a source
that supports it.

**Who checks.** Best is a reviewer that did not write the draft: a subagent given only the drafted
text with its citation marks and the `.bib`. Otherwise you check, from retrieval and never from
memory, and the delivery note says the check ran in the drafting context. With no retrieval at all,
cite only references the author supplied, at the "X studied Y" level, add none, and say the citations
were not checked.

**When.** Before any draft that cites anything leaves your hands, and again on the sentences you
change after a fix.

**What the delivery note lists.** Every entry not `verified` and why, and every sentence you lowered
or held for the author.

**What this does not show.** That a reference exists and a sentence does not outrun it — not that
the source's own finding is right, and nothing about numbers or details that cite nothing.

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

