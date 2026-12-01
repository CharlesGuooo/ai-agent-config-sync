# CS-native sources

- [OpenReview — the one worth the most](#openreview--the-one-worth-the-most)
- [The rest](#the-rest)
- [Implementations and the state of the art](#implementations-and-the-state-of-the-art)
- [Credentials](#credentials)
- [Snowballing](#snowballing)
- [Thematic, not paper-by-paper](#thematic-not-paper-by-paper)
- [Gap vocabulary](#gap-vocabulary)

`paper-lookup` in the literature sub-pack covers the general scholarly APIs (arXiv, Semantic
Scholar, OpenAlex, Crossref and others) and does Phase 1's citation-graph work. The sources below
are the CS-specific ones this skill needs on top of it.

---

## OpenReview — the one worth the most

**Reviewer objections are expert-written, pre-labelled, published gap statements.** Nothing else
available gives you a domain expert stating, in writing, exactly what a paper failed to do. When a
reviewer writes *"no compute-matched baseline"* or *"not evaluated beyond 7B"*, the anomaly is
already derived; you only have to record it.

- **Access:** API v2, `https://api2.openreview.net`; API v1 (`api.openreview.net`) holds mainly
  venues from before 2024. **Anonymous requests for notes are refused with HTTP 403** (checked
  2026-12-01), so reading submissions and reviews needs a login.
- **With a login** (`pip install openreview-py`; `OPENREVIEW_USERNAME` and `OPENREVIEW_PASSWORD`
  set in the environment). OpenReview allows one account per person, so this is the human's own,
  used only if they choose; paper-lookup's `references/openreview.md` has the rules. Without it,
  log OpenReview as not reached; a human can still export a forum from the browser:

  ```python
  import openreview

  # Reads OPENREVIEW_USERNAME and OPENREVIEW_PASSWORD itself. Pass baseurl: without it (or
  # OPENREVIEW_API_BASEURL_V2) the client points at localhost.
  client = openreview.api.OpenReviewClient(baseurl="https://api2.openreview.net")
  venue_id = "ICLR.cc/2025/Conference"
  venue = client.get_group(venue_id).content
  submissions = client.get_all_notes(
      invitation=f"{venue_id}/-/{venue['submission_name']['value']}", details="replies")
  review = venue["review_name"]["value"]  # "Official_Review" at most venues
  reviews = [r for s in submissions for r in s.details["replies"]
             if any(i.endswith(review) for i in r["invitations"])]
  ```

  The venue group also names `meta_review_name`, `decision_name` and `rebuttal_name`, and the same
  replies carry those notes and the official comments.
- **Use an account that holds no reviewer or chair role.** Such an account can open confidential
  submissions, and an agent must never read a manuscript received under review confidentiality. An
  account with multi-factor login stops at an interactive code prompt that an unattended session
  cannot answer; treat that as not reached.
- **Without a login, or when it fails:** write "OpenReview not reached", with the date, in
  `SEARCH-LOG.md` as a limit of the search boundary. Do not stand in for the threads with summaries
  of them from elsewhere.
- **Where the value is:** the *rejected* and *borderline* papers as much as the accepted ones. A
  rejection thread is a list of the field's current standards, written by people applying them

**Coverage boundary — record this in `SEARCH-LOG.md`, do not let it be assumed:**

| Venue | On OpenReview |
|---|---|
| ICLR | Yes, thoroughly, many years |
| NeurIPS | Recent years |
| TMLR | Yes |
| ACL / EMNLP | Partially (ARR) |
| Many workshops | Yes |
| **CVPR, ICCV, ECCV** | **No** |
| **ICML** | **No** |
| **Journals** | **No** |

So an anomaly sourced only from OpenReview is scoped to that slice of the field. Say so. Coverage
shifts from year to year; check the venue's group page for the year you cite and record what you
found.

## The rest

**arXiv** — `export.arxiv.org/api/query` through `paper-lookup`, no key, at most one request every
three seconds. Restrict keyword searches to the AI categories by default: `cs.LG`, `stat.ML`,
`cs.AI`, `cs.CL`, `cs.CV`, `eess.IV`, `cs.SD`, `eess.AS`, `cs.RO` and `cs.GR` (graphics: neural
rendering, 3D reconstruction and generation). Add the ones the direction touches, such as `cs.CR`
for security or `cs.HC` for studies with people, and write the category filter into `SEARCH-LOG.md`:
it bounds the search as much as the query string does.

**ACL Anthology** — `aclanthology.org`. Complete NLP/CL proceedings (ACL, EMNLP, NAACL, COLING,
TACL, CL journal), per-paper BibTeX. Browse by venue and year. The authoritative source for NLP
citations; `paper-lookup` has no equivalent.

**DBLP** — query it over SPARQL: `https://sparql.dblp.org/sparql`, free, no key, a GET with the
query in `query` and the header `Accept: application/sparql-results+json`. 7M+ CS publications with
complete venue and author bibliographies. Best for author disambiguation ("which of the four people
with this name"), venue completeness, and verifying metadata before it goes in a `.bib`.

```sparql
PREFIX dblp: <https://dblp.org/rdf/schema#>
SELECT ?paper ?year ?venue WHERE {
  ?paper dblp:title ?title ; dblp:yearOfPublication ?year .
  OPTIONAL { ?paper dblp:publishedIn ?venue }
  FILTER(CONTAINS(LCASE(?title), "attention is all you need"))
} LIMIT 5
```

Authors are `dblp:authoredBy` and the landing page is `dblp:primaryDocumentPage`. DBLP titles end
with a full stop; strip it before comparing titles. The search API (`dblp.org/search/publ/api`) and
the per-record `.bib` pages sit behind a bot wall that answers HTTP 202 with an HTML challenge page
(checked 2026-12-01), so a 2xx status from them is not a result.

## Implementations and the state of the art

Papers with Code is gone: its site and its API redirect to Hugging Face's trending papers (checked
2026-12-01). Its two uses here now go through the Hugging Face Hub, whose reads need no token.

**Does an implementation exist?** For an arXiv id:

- `https://huggingface.co/api/papers/<id>`: metadata, including the linked GitHub repository and
  project page;
- `https://huggingface.co/api/models?filter=arxiv:<id>`, and likewise `datasets` and `spaces`: Hub
  artifacts whose cards cite the paper;
- `https://huggingface.co/papers/<id>.md`: the paper as Markdown, built from arXiv's HTML.

A 404 means the paper is not indexed on Hugging Face, not that no code exists.

**What is the actual state of the art on a benchmark, as opposed to what a paper claims?** Read
results together with where they came from:

- the benchmark dataset's leaderboard on the Hub, where one exists, and the benchmark's own official
  leaderboard;
- per model, `https://huggingface.co/api/models/<repo>?expand[]=evalResults` (the newer
  `.eval_results/` files) and the `model-index` field of `https://huggingface.co/api/models/<repo>`
  (the older card metadata).

Record each number with who reported it, its `source` URL, the dataset revision or split, and the
settings (shots, decoding, tools). Most results are self-reported by the model's authors; the Hub
marks a result `verified` only when it can audit the run, and an unmerged pull request shows as
community-provided. **A number reported only by its authors, with no independent result located,
is an anomaly to record, not a baseline to build on.**

## Credentials

All free, all optional, all read from the environment. Never print them, never write them into a
file, and never put one in a URL you record: send keys as headers.

| Variable | Used for | Without it |
|---|---|---|
| `S2_API_KEY` | Semantic Scholar, header `x-api-key` | Keyless requests share one pool and often get HTTP 429 |
| `OPENALEX_API_KEY` | OpenAlex, header `Authorization: Bearer <key>` | Keyless requests share a small daily budget per IP |
| `OPENREVIEW_USERNAME`, `OPENREVIEW_PASSWORD` | OpenReview API v2 through openreview-py | OpenReview is not reached |

`paper-lookup` reads the first two itself. A source that answered 429, 403 or a challenge page was
not searched: write it in `SEARCH-LOG.md` as a limit of the boundary. Do not sign up for a key on
the user's behalf because an API response suggests it.

## Snowballing

Both directions, and the asymmetry matters.

- **Backward** — the anchors' reference lists. Gets you the foundations.
- **Forward** — who cites the anchors *now*. Gets you what is live. This is the direction that
  finds the contradiction, because a paper that disagrees with an anchor cites it.

**A paper cited by several of your included papers is likely seminal even if its own citation count
is modest.** Co-citation within your own corpus is a better signal than a global count, and it is
not subject to the ossification problem that makes global counts misleading in a large field.

## Thematic, not paper-by-paper

When the map gets written, organise by **theme**, never by study.

> **Anti-pattern — study-by-study summary.** "Zhang et al. found X. Liu et al. found Y. Wang et al.
> found Z." That is a list, not a synthesis, and it makes contradictions invisible: X and Y may be
> incompatible and the format will never surface it.

Organise by what is being claimed, and put the papers that disagree in the same paragraph. The
contradictions are the product.

## Gap vocabulary

Four buckets, carried over from the review template this skill replaces. Use them to *label* a gap
once found — they are not a procedure for finding one, and they are not the five patterns in
SKILL.md, which are.

| Bucket | Meaning |
|---|---|
| **Knowledge** | An unanswered research question |
| **Methodological** | A study-design or measurement problem |
| **Practical** | A research-to-practice gap |
| **Settings** | Underrepresented tasks, domains or contexts |

**Not used here: the seven-gap taxonomies from the evidence-synthesis literature.** The widely
circulated one is an unrefereed workshop paper with no empirical validation, and its "population
gap" has no ML analogue. Four checkable buckets beat seven borrowed ones.
