# Hugging Face Papers (read-only)

Hugging Face paper pages (`hf.co/papers`) sit on top of arXiv and cover AI and computer-science
papers. Each page can link the paper's model checkpoints, datasets and Spaces on the Hub, a GitHub
repository and a project page. A paper is indexed automatically when a model card, dataset card or
Space README cites its arXiv or HF paper URL; the Daily Papers feed is a promoted subset that
authors or users submit within 14 days of the arXiv posting.

Use it for three things the other sources here do not give you:

- the full text of an arXiv paper as Markdown, converted from arXiv's HTML rendering;
- the artifacts linked to a paper (models, datasets, Spaces, code), which is the closest successor
  to the "implementation exists" links Papers with Code used to provide;
- a hybrid semantic and keyword search over AI papers, and the daily and trending lists.

Every endpoint below is a public read and needs no token. Checked without `HF_TOKEN` on
2026-12-01: the `.md` page, `/api/papers/{id}`, `/api/papers/search`, `/api/daily_papers` and
`/api/models?filter=arxiv:` all returned HTTP 200. Do not send `HF_TOKEN` for reads.

## Parse the paper ID first

The paper ID is the arXiv ID, with or without a version suffix.

| Input | Paper ID |
| --- | --- |
| `https://huggingface.co/papers/2602.08025` | `2602.08025` |
| `https://huggingface.co/papers/2602.08025.md` | `2602.08025` |
| `https://arxiv.org/abs/2602.08025` | `2602.08025` |
| `https://arxiv.org/pdf/2602.08025` | `2602.08025` |
| `2602.08025v1` | `2602.08025v1` |

## The paper as Markdown

```bash
curl -s "https://huggingface.co/papers/{PAPER_ID}.md"
# or the normal page URL with content negotiation
curl -s -H "Accept: text/markdown" "https://huggingface.co/papers/{PAPER_ID}"
```

The Markdown is built from `https://arxiv.org/html/{PAPER_ID}`. Two exceptions:

- When arXiv has no HTML version, the content falls back to the HF paper page itself, which is
  little more than the abstract. Do not summarise "the paper" from that.
- HTTP 404 means the paper is not indexed on HF yet. Fall back to `https://arxiv.org/abs/{PAPER_ID}`
  or the PDF.

The Markdown is converted text: tables, equations and figure captions can be mangled. Before you
quote a number from it, check the number against the PDF of the version you cite.

## Structured metadata

```bash
curl -s "https://huggingface.co/api/papers/{PAPER_ID}"
```

On 2026-12-01 the record for `1706.03762` carried `id`, `authors` (names, plus HF usernames for
authors who claimed the paper), `publishedAt`, `title`, `summary` (the abstract), `upvotes`,
`ai_summary`, `ai_keywords`, `linkedModels`, `numTotalModels`, `linkedDatasets`,
`numTotalDatasets`, `linkedSpaces` and `numTotalSpaces`. `githubRepo` and `projectPage` appear when
someone set them.

`ai_summary` and `ai_keywords` are machine-generated. They are not the abstract and not the
authors' claims; never quote or cite them as either.

## Artifacts linked to a paper

```bash
curl -s "https://huggingface.co/api/models?filter=arxiv:{PAPER_ID}"
curl -s "https://huggingface.co/api/datasets?filter=arxiv:{PAPER_ID}"
curl -s "https://huggingface.co/api/spaces?filter=arxiv:{PAPER_ID}"
```

A linked artifact is linked by whoever wrote its card, not by the authors, so a match says "this
repository cites the paper", not "this is the official implementation". Check the repository owner
against the author list or the paper's own code link.

To cite a model or dataset you used, record its exact revision: `/api/models/{repo_id}` and
`/api/datasets/{repo_id}` return the current commit as `sha` (on 2026-12-01
`google-bert/bert-base-uncased` returned `86b5e0934494bd15c9632b12f734a8a67f723594`). How to cite
it at that revision is in bibtex-manager's `references/versions-and-artifacts.md`.

Results that a model card reports in its `model-index` block are self-reported by whoever wrote the
card. Quote them as "reported in the model card of `<repo>` at revision `<sha>`", never as an
established state of the art.

## Search

```bash
curl -s "https://huggingface.co/api/papers/search?q=vision+language+action&limit=20"
```

Hybrid semantic and full-text search over title, authors and content. `q` is at most 250
characters; `limit` is 1 to 120. Each result wraps the paper record in a `paper` object. A semantic
search returns near neighbours, not exact matches, so treat the list as candidates and record the
query as part of your search boundary.

## Daily papers

```bash
curl -s "https://huggingface.co/api/daily_papers?p=0&limit=20&date=2026-11-30&sort=publishedAt"
```

| Parameter | Meaning |
| --- | --- |
| `p` | page number |
| `limit` | 1 to 100 |
| `date` | RFC 3339 full date, e.g. `2026-11-30` |
| `week` | ISO week, e.g. `2026-W48` |
| `month` | e.g. `2026-11` |
| `submitter` | filter by submitter |
| `sort` | `publishedAt` or `trending` |

Upvotes and trending rank attention on one website. They are not a measure of quality, and the
feed is not a complete list of the day's AI papers.

## Errors

- 404 on the page, the `.md` page or `/api/papers/{id}`: the paper is not indexed on HF yet.
- No match for an ID: check the arXiv ID you extracted, including any version suffix.

## What is left out on purpose

The Hub also has write endpoints for paper pages: claiming authorship, indexing a paper and
updating a paper's links. They act on the user's Hugging Face account, so this skill does not use
them.

Sources: adapted from the huggingface-papers skill in the huggingface/skills repository
(Apache-2.0) at commit `386571e`. Kept the read-only endpoints; removed the claim, index and update-links endpoints
and the token on reads; added the provenance notes, the keyless checks and the revision lookup.
