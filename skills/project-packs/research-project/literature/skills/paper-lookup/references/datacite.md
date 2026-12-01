# DataCite

DataCite registers the DOIs that Crossref does not: arXiv's own DOIs (`10.48550/arXiv.{id}`),
Zenodo's (`10.5281/zenodo.{n}`), and most dataset and software DOIs. A DOI that Crossref answers
with 404 is often a DataCite DOI, so check here before calling a DOI broken.

## Endpoint

```
GET https://api.datacite.org/dois/{url-encoded DOI}
```

No key. The DOI is case-insensitive; encode the `/` as `%2F`.

```bash
curl -s "https://api.datacite.org/dois/10.48550%2Farxiv.1706.03762"
```

## Response, checked 2026-12-01

A found DOI returns HTTP 200 and a JSON:API document. The fields that matter sit under
`data.attributes`:

| Field | Holds |
|---|---|
| `data.id` | the DOI, lower-cased (`10.48550/arxiv.1706.03762`) |
| `titles[].title` | title(s); the first is the main one |
| `creators[]` | ordered authors: `name` ("Vaswani, Ashish"), `familyName`, `givenName`, `nameType` |
| `publicationYear` | integer year |
| `types.resourceTypeGeneral` | `Preprint` for arXiv, `Dataset`, `Software`, ... |
| `version` | for arXiv DOIs, the latest version number (7 for 1706.03762) |
| `relatedIdentifiers` | links to other versions or works, when the registrant supplied them |

An unknown DOI returns HTTP **404** with
`{"errors":[{"status":"404","title":"The resource you are looking for doesn't exist."}]}`.

It is not Crossref's schema: there is no `message` wrapper and no `container-title`. Map fields
explicitly rather than reusing a Crossref parser.

## When neither Crossref nor DataCite knows a DOI

Other registration agencies exist. Ask the resolver without following the redirect:

```bash
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" "https://doi.org/10.1234/example"
```

A 30x with a `Location` means the DOI is registered somewhere; a 404 (seen 2026-12-01 for an
invented DOI) means it is not registered anywhere. Content negotiation on `doi.org` with
`Accept: application/x-bibtex` works for Crossref and DataCite DOIs alike.
