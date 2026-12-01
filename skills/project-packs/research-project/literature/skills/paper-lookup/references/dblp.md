# DBLP (SPARQL)

DBLP is the reference bibliography for computer science: one curated record per paper version,
with the venue as DBLP names it, the author order, the pages, and disambiguated author identities.
For AI papers it answers two questions the other sources answer badly: "which venue published this
preprint?" and "what exactly is this paper's record?".

## Which endpoint

| Endpoint | State, checked 2026-11-30 and 2026-12-01 |
|---|---|
| `https://dblp.org/search/publ/api` and the `https://dblp.org/rec/{key}.bib` exports | Behind an anti-bot wall: HTTP **202** with an HTML challenge page on all three mirrors. A 2xx that is not data; do not parse it as a result |
| `https://sparql.dblp.org/sparql` | Works: HTTP 200, `application/sparql-results+json`, no key |
| The XML dump, `https://dblp.org/xml/` | Works; the route for bulk needs |

Use SPARQL for lookups. Send the query as the `query` parameter of a GET, URL-encoded, with
`Accept: application/sparql-results+json`.

```bash
curl -s -G "https://sparql.dblp.org/sparql" \
  -H "Accept: application/sparql-results+json" \
  --data-urlencode "query@query.rq"
```

Writing the query to a file and passing `query@file` keeps quotes and braces out of the shell.

## The data model

- A record's IRI is `https://dblp.org/rec/{key}`, where `{key}` is the DBLP key, e.g.
  `conf/nips/VaswaniSPUJGKP17` (the NeurIPS 2017 paper) or `journals/corr/abs-1810-04805` (an arXiv
  record; DBLP files arXiv under `journals/corr`). A BibTeX key exported by DBLP is `DBLP:` plus
  this key.
- Predicates use the prefix `dblp: <https://dblp.org/rdf/schema#>`. Seen on 2026-12-01:
  `dblp:title` (ends with a full stop), `dblp:yearOfPublication`, `dblp:publishedIn` (DBLP's short
  venue name, e.g. `NIPS`, `NAACL-HLT (1)`, `CoRR`), `dblp:pagination`, `dblp:doi`,
  `dblp:documentPage`, `dblp:primaryDocumentPage`, `dblp:listedOnTocPage`, `dblp:bibtexType`,
  `dblp:numberOfCreators`, and `dblp:hasSignature` for the ordered authors.
- Each signature carries `dblp:signatureOrdinal` (1-based) and `dblp:signatureDblpName`. DBLP adds
  a four-digit number to names it disambiguates, e.g. `Wei Li 0001`; strip it before comparing
  names.
- **DOIs are stored as upper-cased IRIs**, `https://doi.org/10.18653/V1/N19-1423`. A query with
  the lower-case form returned nothing; upper-case the DOI before you match on it.

## Query: one record by key

```sparql
PREFIX dblp: <https://dblp.org/rdf/schema#>
SELECT ?title ?year ?venue ?pages ?ordinal ?name WHERE {
  VALUES ?pub { <https://dblp.org/rec/conf/nips/VaswaniSPUJGKP17> }
  ?pub dblp:title ?title .
  OPTIONAL { ?pub dblp:yearOfPublication ?year }
  OPTIONAL { ?pub dblp:publishedIn ?venue }
  OPTIONAL { ?pub dblp:pagination ?pages }
  OPTIONAL { ?pub dblp:hasSignature ?sig .
             ?sig dblp:signatureOrdinal ?ordinal ; dblp:signatureDblpName ?name }
} ORDER BY ?ordinal
```

One row per author, in order. On 2026-12-01 this returned "Attention is All you Need.", 2017,
`NIPS`, `5998-6008` and eight authors from Ashish Vaswani to Illia Polosukhin. A key that does not
exist returns HTTP 200 with an empty `bindings` list, so an empty result is the "not found" signal.

## Query: every version of a paper by its exact title

```sparql
PREFIX dblp: <https://dblp.org/rdf/schema#>
SELECT ?pub ?venue ?year WHERE {
  ?pub dblp:title "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding." .
  OPTIONAL { ?pub dblp:publishedIn ?venue }
  OPTIONAL { ?pub dblp:yearOfPublication ?year }
}
```

Returned two records on 2026-12-01: `conf/naacl/DevlinCLT19` (`NAACL-HLT (1)`, 2019) and
`journals/corr/abs-1810-04805` (`CoRR`, 2018). That pair is the preprint and its archival version.
The match is exact, including DBLP's trailing full stop and its capitalisation, so take the title
from a record (arXiv or Semantic Scholar) rather than from memory, and when nothing comes back, try
the title as DBLP writes it before concluding there is no archival version.

## Query: a record by DOI

```sparql
PREFIX dblp: <https://dblp.org/rdf/schema#>
SELECT ?pub ?title ?venue ?year WHERE {
  ?pub dblp:doi <https://doi.org/10.18653/V1/N19-1423> ;
       dblp:title ?title .
  OPTIONAL { ?pub dblp:publishedIn ?venue }
  OPTIONAL { ?pub dblp:yearOfPublication ?year }
}
```

## Limits

- DBLP covers computer science. A paper outside it, or too recent for the last update, is simply
  absent; an empty result is a coverage statement, not evidence that the paper does not exist.
- DBLP's `CoRR` records are arXiv versions. A paper whose only DBLP record is under
  `journals/corr` has no archival version that DBLP knows of.
- For BibTeX, prefer the venue's own export (`references/proceedings.md`) over a hand-built entry.
  The `.bib` export from dblp.org is behind the same bot wall as the search API.
