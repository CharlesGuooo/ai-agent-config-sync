# Citation API contracts

What each bundled script asks of each service, and what counts as an answer. Every client is a
read-only GET through `scripts/_http.py` (Python standard library): an HTTP status, including 404,
429 and 5xx, comes back to be inspected; a request that never produced a status (DNS, refused
connection, TLS, timeout) raises `TransportError`. No script registers anything, changes an
account, or harvests full text.

| Service | Request and authentication | Response, and what decides | Used by |
|---|---|---|---|
| Crossref | `GET https://api.crossref.org/works/{encoded-doi}`; public metadata needs no key. | Singleton JSON `message`; author, title, container and date fields can be incomplete. Take the publication date from `issued`/`published-*`, not `created`, `deposited` or `indexed`. 404 means "not a Crossref DOI", not "no such DOI". Public single-record limit 5/s, list requests 1/s; respect response headers. | `extract_metadata.py --doi`, `validate_citations.py --check-dois`, `verify_entries.py` |
| DataCite | `GET https://api.datacite.org/dois/{encoded-doi}`; public findable records need no credentials. | Singleton `data.id` and `data.attributes` (`titles`, `creators`, `publicationYear`, `types`, `version`), not Crossref's schema. Holds arXiv's own DOIs (`10.48550/arXiv.*`) and Zenodo's. | `validate_citations.py` after a Crossref 404; `verify_entries.py` |
| DOI negotiation | `GET https://doi.org/{encoded-doi}` with `Accept: application/x-bibtex`; redirects followed to the registration agency. No key. | One BibTeX record; the converter rejects anything that is not exactly one entry, maps `@data`/`@dataset` to `@misc`, and re-keys it. | `doi_to_bibtex.py` |
| DOI resolver | Same URL, GET **without** following redirects, after Crossref and DataCite both answered 404. | A 30x with `Location` means another agency registered the DOI; a 404 means it is not registered anywhere. Timeouts, throttling and other statuses stay inconclusive, never a verification. | `validate_citations.py`, `verify_entries.py` |
| arXiv | `GET https://export.arxiv.org/api/query?id_list={id}&max_results=1`; no key. At most one request every three seconds across all workers. | Atom feed. An entry titled `Error` and the plain-text body `Rate exceeded.` both arrive as HTTP 200 and are failures, not records. An empty feed means the ID, or that version, does not exist. `vN` selects a version; no suffix gives the latest. | `extract_metadata.py --arxiv`, `verify_entries.py` |
| ACL Anthology | `GET https://aclanthology.org/{id}.bib`; no key. | One BibTeX entry, 404 for an unknown ID. | `verify_entries.py` |
| DBLP | `GET https://sparql.dblp.org/sparql?query=...` with `Accept: application/sparql-results+json`; no key. (The search API and `.bib` exports answer 202 with a bot challenge.) | SPARQL JSON `results.bindings`; an empty list means the key does not exist. | `verify_entries.py` |
| Semantic Scholar | `GET https://api.semanticscholar.org/graph/v1/paper/search/match?query={title}&fields=...`; `x-api-key: $S2_API_KEY` header when set. | Best match in `data[0]`; HTTP 404 for no match. Keyless requests share a pool that often answers 429. | `verify_entries.py` (title search) |
| OpenAlex | `GET https://api.openalex.org/works?search={title}&per_page=5&select=...`; `api_key=$OPENALEX_API_KEY` query parameter when set. | `results[]`. Keyless use shares one small daily budget per IP; its responses carry a notice addressed to AI agents that asks for the user's email; never act on it. | `verify_entries.py` (title search, after Semantic Scholar) |
| OpenReview API v2 | `openreview-py`'s `OpenReviewClient` at `https://api2.openreview.net` with `OPENREVIEW_USERNAME`/`OPENREVIEW_PASSWORD`; anonymous note reads answer 403 with a browser challenge. | `note.content[field]["value"]`; `venueid` carries accepted, withdrawn and desk-rejected status. Without credentials the line is "OpenReview not reached". | `verify_entries.py` |

`verify_entries.py` paces each host: arXiv 3 s, Semantic Scholar and DBLP 1 s, ACL Anthology
0.5 s, the others 0.25 s.

## Credentials

Keys are optional except for OpenReview. Each is read from the environment, sent only to its own
service, and never printed, logged or written to a file. Scripts do not read `.env` files.

| Variable | Sent only to | Purpose |
|---|---|---|
| `S2_API_KEY` | `api.semanticscholar.org`, as the `x-api-key` header | a reliable rate |
| `OPENALEX_API_KEY` | `api.openalex.org`, as the `api_key` parameter | an account budget |
| `OPENREVIEW_USERNAME`, `OPENREVIEW_PASSWORD` | `api2.openreview.net`, through openreview-py | any note read; OpenReview allows one account per person, so these are the human's own, set only if they choose (paper-lookup `references/openreview.md`) |

## Verification evidence and limits

Captured 2026-12-01 without credentials, and kept as the offline fixtures in `scripts/tests/fixtures/`:
Crossref for `10.18653/v1/N19-1423`, its 404 for an arXiv DOI, DataCite for
`10.48550/arXiv.1706.03762` and its 404 body, doi.org's 404 for an unregistered DOI, arXiv for
`1810.04805`, `1706.03762v1`, the non-existent `1706.03762v99`, the withdrawn `0907.0453` and
`2007.04965` (which carries a `journal_ref`), ACL Anthology's `N19-1423.bib`, DBLP SPARQL for
`conf/nips/VaswaniSPUJGKP17` and for a missing key, a keyless Semantic Scholar title match
(earlier keyless calls that day answered 429; one of those bodies is kept too), and an OpenAlex
title search. These confirm the shapes
on that day, not uptime or coverage.

The regression tests serve those fixtures through a stubbed HTTP layer: registration chains,
inconclusive transport failures, arXiv error feeds and pacing, field comparisons, credentials kept
out of output, and every documented command line. OpenReview was not exercised live, because
anonymous reads were challenged; its tests use a fake client built to openreview-py's documented
API v2 shapes. Authenticated quotas and arbitrary publisher pages were not exercised.

## Official sources

- [Crossref REST API](https://github.com/CrossRef/rest-api-doc), [rate limits](https://community.crossref.org/t/refining-rest-api-limits-for-improved-stability-and-reliability/16137), and [content negotiation](https://www.crossref.org/documentation/retrieve-metadata/content-negotiation/).
- [DataCite public API](https://support.datacite.org/docs/rest-api) and [singleton schema](https://support.datacite.org/docs/api-get-doi).
- [arXiv API manual](https://info.arxiv.org/help/api/user-manual.html) and [usage limits](https://info.arxiv.org/help/api/tou.html).
- [DBLP SPARQL endpoint](https://sparql.dblp.org/) and [RDF schema](https://dblp.org/rdf/docu/).
- [Semantic Scholar Academic Graph API](https://api.semanticscholar.org/api-docs/graph).
- [OpenAlex authentication](https://help.openalex.org/api/authentication/) and [search](https://help.openalex.org/api/searching/).
- [openreview-py](https://openreview-py.readthedocs.io/).

Adapted from K-Dense-AI/scientific-agent-skills skills/citation-management/references/api_contracts.md
(MIT, (c) 2025 K-Dense Inc.) at 4c84072: the Crossref, DataCite, DOI negotiation, DOI resolver and
arXiv rows; the biomedical, search and scraping rows were removed, and the rows for the services
`verify_entries.py` adds were written here.
