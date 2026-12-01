# Metadata Extraction Guide

Comprehensive guide to extracting accurate citation metadata from DOIs, arXiv IDs, venue identifiers and URLs.

Adapted from K-Dense-AI/scientific-agent-skills skills/citation-management/references/metadata_extraction.md
(MIT, (c) 2025 K-Dense Inc.) at 4c84072, cut to AI venues here.

## Overview

Accurate metadata is essential for proper citations. This guide covers:
- Identifying paper identifiers (DOI, arXiv ID, ACL Anthology ID, DBLP key, OpenReview forum)
- Querying metadata APIs (Crossref, DataCite, arXiv)
- Required BibTeX fields by entry type
- Handling edge cases and special situations
- Validating extracted metadata

## Paper Identifiers

### DOI (Digital Object Identifier)

**Format**: `10.XXXX/suffix`

**Examples**:
```
10.18653/v1/N19-1423               # ACL Anthology (NAACL 2019), registered with Crossref
10.1609/aaai.v34i07.6693           # AAAI 2020
10.1109/ICASSP39728.2021.9413901   # IEEE ICASSP 2021
10.48550/arXiv.1706.03762          # arXiv's own DOI, registered with DataCite
```

**Properties**:
- Permanent identifier
- Most reliable for metadata
- Resolves to current location
- Publisher-assigned

**Where to find**:
- First page of article
- Article webpage
- Crossref, Semantic Scholar, DBLP
- Usually prominent on publisher site

### arXiv ID

**Format**: YYMM.NNNNN or archive/YYMMNNN

**Examples**:
```
2103.14030        # New format (since 2007)
2401.12345        # 2024 submission
arXiv:hep-th/9901001  # Old format
```

**Properties**:
- Preprints (not peer-reviewed)
- Physics, math, CS, q-bio, etc.
- Version tracking (v1, v2, etc.)
- Free, open access

**Where to find**:
- arXiv.org
- Often cited before publication
- Paper PDF header

### Other Identifiers

**ISBN** (Books):
```
978-0-12-345678-9
0-123-45678-9
```

**arXiv category**:
```
cs.LG    # Machine Learning
cs.CL    # Computation and Language
cs.CV    # Computer Vision and Pattern Recognition
cs.RO    # Robotics
eess.AS  # Audio and Speech Processing
stat.ML  # Statistics - Machine Learning
```

## Metadata APIs

### CrossRef API

**Primary source for DOIs** - Most comprehensive metadata for journal articles.

**Base URL**: `https://api.crossref.org/works/`

**No API key required**. Identify your application with `User-Agent`; add your
own contact email as `mailto` for the polite pool. Single-record requests are
limited to 5/s public or 10/s polite; list queries to 1/s or 3/s respectively.
Read response rate/concurrency headers and back off on 429. See the current
[Crossref limits](https://community.crossref.org/t/refining-rest-api-limits-for-improved-stability-and-reliability/16137).

#### Basic DOI Lookup

**Request**:
```
GET https://api.crossref.org/works/10.1038/s41586-021-03819-2
```

**Response** (simplified):
```json
{
  "message": {
    "DOI": "10.1038/s41586-021-03819-2",
    "title": ["Article title here"],
    "author": [
      {"given": "John", "family": "Smith"},
      {"given": "Jane", "family": "Doe"}
    ],
    "container-title": ["Nature"],
    "volume": "595",
    "issue": "7865",
    "page": "123-128",
    "published-print": {"date-parts": [[2021, 7, 1]]},
    "publisher": "Springer Nature",
    "type": "journal-article",
    "ISSN": ["0028-0836"]
  }
}
```

#### Fields Available

**Identity/type fields**:
- `DOI`: Digital Object Identifier
- `title`: Article title (array; may be absent or empty)
- `type`: Content type (journal-article, book-chapter, etc.)

**Usually present**:
- `author`: Array of author objects
- `container-title`: Journal/book title
- `published-print`, `published-online`, `published`, or `issued`: Publication date (do not substitute registration/deposit dates)
- `volume`, `issue`, `page`: Publication details
- `publisher`: Publisher name

**Sometimes present**:
- `abstract`: Article abstract
- `subject`: Subject categories
- `ISSN`: Journal ISSN
- `ISBN`: Book ISBN
- `reference`: Reference list
- `is-referenced-by-count`: Citation count

#### Content Types

CrossRef `type` field values:
- `journal-article`: Journal articles
- `book-chapter`: Book chapters
- `book`: Books
- `proceedings-article`: Conference papers
- `posted-content`: Preprints
- `dataset`: Research datasets
- `report`: Technical reports
- `dissertation`: Theses/dissertations

### arXiv API

**Preprints in CS, statistics, EE and more** - Free, open access.

**Base URL**: `https://export.arxiv.org/api/query`

**No API key required**

#### arXiv ID to Metadata

**Request**:
```
GET https://export.arxiv.org/api/query?id_list=1706.03762
```

**Response**: Atom XML

```xml
<!-- Illustrative response shape; namespaces are declared on the feed. -->
<entry>
  <id>http://arxiv.org/abs/1706.03762v7</id>
  <title>Attention Is All You Need</title>
  <author><name>Ashish Vaswani</name></author>
  <!-- Additional authors omitted in this schematic, never omit them in a citation. -->
  <published>2017-06-12T17:57:34Z</published>
  <summary>Abstract text...</summary>
  <category term="cs.CL" scheme="http://arxiv.org/schemas/atom"/>
</entry>
```

#### Key Fields

- `id`: arXiv URL
- `title`: Preprint title
- `author`: Author list
- `published`: First version date
- `updated`: Latest version date
- `summary`: Abstract
- `arxiv:doi`: Optional DOI; verify its registration metadata before calling it a published version
- `arxiv:journal_ref`: Journal reference if published
- `category`: arXiv categories

#### Version Tracking

arXiv tracks versions:
- `v1`: Initial submission
- `v2`, `v3`, etc.: Revisions

**Always check** for an archival version (conference or journal) using `arxiv:journal_ref`,
Semantic Scholar and DBLP; see `references/versions-and-artifacts.md`.
A DOI alone does not prove peer review. The script preserves an explicit `vN`
identifier; an unversioned request retrieves the current version. Make at most
one request every three seconds over one connection across all your workers.
The script enforces this interval within one extractor instance and rejects
Atom error entries even when the transport returns HTTP 200.

### DataCite API

**Research datasets, software, other outputs** - Assigns DOIs to non-traditional scholarly works.

**Base URL**: `https://api.datacite.org/dois/`

**Similar to CrossRef** but for datasets, software, code, etc.

**Request**:
```
GET https://api.datacite.org/dois/10.5281/zenodo.1234567
```

**Response**: JSON:API object at `data.attributes`, including `titles`, `creators`,
`publicationYear`, and `types`; this is not Crossref's `message` schema. A public
GET needs no credentials and retrieves findable records. A missing DataCite or
Crossref record does not prove a DOI is invalid: other agencies register DOIs.

`extract_metadata.py --doi` currently reads Crossref records only. For DataCite
DOIs use `doi_to_bibtex.py` (DOI content negotiation); `validate_citations.py`
also checks DataCite after a Crossref 404. See the
[DataCite singleton guide](https://support.datacite.org/docs/api-get-doi).

## Required BibTeX Fields

### @article (Journal Articles)

**Required**:
- `author`: Author names
- `title`: Article title
- `journal`: Journal name
- `year`: Publication year

**Optional but recommended**:
- `volume`: Volume number
- `number`: Issue number
- `pages`: Page range (e.g., 123--145)
- `doi`: Digital Object Identifier
- `url`: URL if no DOI
- `month`: Publication month

**Example**:
```bibtex
@article{Smith2024,
  author  = {Smith, John and Doe, Jane},
  title   = {Novel Approach to Protein Folding},
  journal = {Nature},
  year    = {2024},
  volume  = {625},
  number  = {8001},
  pages   = {123--145},
  doi     = {10.1038/nature12345}
}
```

### @book (Books)

**Required**:
- `author` or `editor`: Author(s) or editor(s)
- `title`: Book title
- `publisher`: Publisher name
- `year`: Publication year

**Optional but recommended**:
- `edition`: Edition number (if not first)
- `address`: Publisher location
- `isbn`: ISBN
- `url`: URL
- `series`: Series name

**Example**:
```bibtex
@book{Kumar2021,
  author    = {Kumar, Vinay and Abbas, Abul K. and Aster, Jon C.},
  title     = {Robbins and Cotran Pathologic Basis of Disease},
  publisher = {Elsevier},
  year      = {2021},
  edition   = {10},
  isbn      = {978-0-323-53113-9}
}
```

### @inproceedings (Conference Papers)

**Required**:
- `author`: Author names
- `title`: Paper title
- `booktitle`: Conference/proceedings name
- `year`: Year

**Optional but recommended**:
- `pages`: Page range
- `organization`: Organizing body
- `publisher`: Publisher
- `address`: Conference location
- `month`: Conference month
- `doi`: DOI if available

**Example**:
```bibtex
@inproceedings{Vaswani2017,
  author    = {Vaswani, Ashish and Shazeer, Noam and others},
  title     = {Attention is All You Need},
  booktitle = {Advances in Neural Information Processing Systems},
  year      = {2017},
  pages     = {5998--6008},
  volume    = {30}
}
```

### @incollection (Book Chapters)

**Required**:
- `author`: Chapter author(s)
- `title`: Chapter title
- `booktitle`: Book title
- `publisher`: Publisher name
- `year`: Publication year

**Optional but recommended**:
- `editor`: Book editor(s)
- `pages`: Chapter page range
- `chapter`: Chapter number
- `edition`: Edition
- `address`: Publisher location

**Example**:
```bibtex
@incollection{Brown2020,
  author    = {Brown, Peter O. and Botstein, David},
  title     = {Exploring the New World of the Genome with {DNA} Microarrays},
  booktitle = {DNA Microarrays: A Molecular Cloning Manual},
  editor    = {Eisen, Michael B. and Brown, Patrick O.},
  publisher = {Cold Spring Harbor Laboratory Press},
  year      = {2020},
  pages     = {1--45}
}
```

### @phdthesis (Dissertations)

**Required**:
- `author`: Author name
- `title`: Thesis title
- `school`: Institution
- `year`: Year

**Optional**:
- `type`: Type (e.g., "PhD dissertation")
- `address`: Institution location
- `month`: Month
- `url`: URL

**Example**:
```bibtex
@phdthesis{Johnson2023,
  author = {Johnson, Mary L.},
  title  = {Novel Approaches to Cancer Immunotherapy},
  school = {Stanford University},
  year   = {2023},
  type   = {{PhD} dissertation}
}
```

### @misc (Preprints, Software, Datasets)

**Required**:
- `author`: Author(s)
- `title`: Title
- `year`: Year

**For preprints, add**:
- `eprint`, `archiveprefix`, `primaryclass`: the arXiv ID with its version, `arXiv`, the category
- `howpublished` or `note`: what the reader should see, e.g. `arXiv:1810.04805v2`
- `doi`: only a DOI that is actually registered (arXiv's own is `10.48550/arXiv.{id}`)

**Example (preprint)**:
```bibtex
@misc{Devlin2018bert,
  author        = {Devlin, Jacob and Chang, Ming-Wei and Lee, Kenton and Toutanova, Kristina},
  title         = {{BERT}: Pre-training of Deep Bidirectional Transformers for Language Understanding},
  year          = {2018},
  eprint        = {1810.04805v2},
  archiveprefix = {arXiv},
  primaryclass  = {cs.CL},
  howpublished  = {arXiv:1810.04805v2}
}
% Fields from the arXiv record, 2026-12-01. This paper also has an archival version
% (NAACL 2019, doi 10.18653/v1/N19-1423); cite that one unless you quote the preprint.
```

**Example (software)**:
```bibtex
@misc{bert-base-uncased,
  author       = {{Google}},
  title        = {bert-base-uncased},
  year         = {2018},
  howpublished = {Hugging Face model repository, revision 86b5e0934494bd15c9632b12f734a8a67f723594},
  url          = {https://huggingface.co/google-bert/bert-base-uncased/tree/86b5e0934494bd15c9632b12f734a8a67f723594}
}
% Model, dataset and code citations are pinned to a revision; see references/versions-and-artifacts.md.
```

## Extraction Workflows

### From DOI

**Best practice** - Most reliable source:

```bash
# Single DOI
python scripts/extract_metadata.py --doi 10.1038/s41586-021-03819-2

# Multiple DOIs
python scripts/extract_metadata.py \
  --doi 10.1038/nature12345 \
  --doi 10.1126/science.abc1234 \
  --output refs.bib
```

**Process**:
1. Query CrossRef API with DOI
2. Parse JSON response
3. Extract required fields
4. Determine entry type (@article, @book, etc.)
5. Format as BibTeX
6. Validate completeness

### From arXiv ID

**For preprints**:

```bash
python scripts/extract_metadata.py --arxiv 2103.14030
```

**Process**:
1. Query arXiv API with ID
2. Parse Atom XML response
3. Inspect journal reference and DOI for a possible published version
4. If verified as published: take the venue's own record (DOI, ACL Anthology, or the
   proceedings site) instead
5. If not published: Use preprint metadata
6. Format as @misc with preprint note

**Important**: Always check if the preprint has an archival version. `arxiv:journal_ref`
is author-supplied and usually missing for AI papers; see `references/versions-and-artifacts.md`
for the Semantic Scholar and DBLP route.

### From URL

**When you only have URL**:

```bash
python scripts/extract_metadata.py \
  --url "https://aclanthology.org/N19-1423/"
```

**Process**:
1. Parse URL to extract identifier
2. Identify type (DOI, arXiv, or a page to read)
3. Extract identifier from URL
4. Query appropriate API
5. Format as BibTeX

**URL patterns**:
```
# DOI URLs
https://doi.org/10.18653/v1/N19-1423
https://dx.doi.org/10.1609/aaai.v34i07.6693

# Pages whose citation_doi meta tag names the DOI
https://aclanthology.org/N19-1423/

# arXiv URLs
https://arxiv.org/abs/2103.14030
https://arxiv.org/pdf/2103.14030.pdf
```

### Batch Processing

**From file with mixed identifiers**:

```bash
# Create file with one identifier per line
# identifiers.txt:
#   10.18653/v1/N19-1423
#   2103.14030
#   https://doi.org/10.1609/aaai.v34i07.6693

python scripts/extract_metadata.py \
  --input identifiers.txt \
  --output references.bib
```

**Process**:
- Script auto-detects identifier type
- Queries appropriate API
- Combines all into single BibTeX file
- Handles errors gracefully

## Special Cases and Edge Cases

### Preprints Later Published

**Issue**: A preprint is cited, but an archival version (a conference paper, usually) exists.

**Solution**:
1. Look the arXiv ID up in Semantic Scholar (`venue`, `externalIds`) and DBLP; arXiv's own
   `journal_ref` is author-supplied and usually missing.
2. Confirm the venue record is the same paper (first author and title, as in
   `references/verify-against-record.md`).
3. Replace the entry with the venue's official BibTeX.
4. Keep the arXiv ID (with its version) only if you quote something that exists only in the
   preprint.

The full procedure, with the endpoints, is in `references/versions-and-artifacts.md`.

### Multiple Authors (et al.)

**Issue**: Many authors (10+).

**BibTeX practice**:
- Preserve the complete author list from the verified source.
- Let the bibliography style truncate display names; use `and others` only when the source or style requires it.

**Example**:
```bibtex
@article{LargeCollaboration2024,
  author = {First, Author and Second, Author and Third, Author and others},
  ...
}
```

### Author Name Variations

**Issue**: Authors publish under different name formats.

**Standardization**:
```
# Common variations
John Smith
John A. Smith
John Andrew Smith
J. A. Smith
Smith, J.
Smith, J. A.

# BibTeX format (recommended)
author = {Smith, John A.}
```

**Extraction preference**:
1. Use full name if available
2. Include middle initial if available
3. Format: Last, First Middle

### No DOI Available

**Issue**: Most AI venues assign no DOI: NeurIPS, ICML and the rest of PMLR, ICLR, JMLR, TMLR.
Older papers and books may have none either.

**Solutions**:
1. Take the venue's official BibTeX (paper-lookup's `references/proceedings.md` lists where each
   venue keeps it)
2. Keep the stable locator: the proceedings URL, the ACL Anthology ID, the OpenReview forum, or the
   arXiv ID with its version
3. Use ISBN for books
4. Check the entry with `scripts/verify_entries.py`, which looks DOI-less entries up by arXiv ID,
   ACL ID, DBLP key, OpenReview forum, or title and first author

### Conference Papers vs Journal Articles

**In AI the conference paper is usually the archival version.** NeurIPS, ICML, ICLR, CVPR, ACL
and their peers are the primary record; a journal paper that extends a conference paper (a TPAMI
or JMLR extension, say) is a different publication with more content.

**Best practice**:
- Cite the version you read and quote from
- Never merge a conference paper and its journal extension into one entry
- If both matter, cite both, as two entries

**If citing the conference version**:
```bibtex
@inproceedings{Vaswani2017attention,
  author    = {Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob and
               Jones, Llion and Gomez, Aidan N and Kaiser, \L ukasz and Polosukhin, Illia},
  title     = {Attention is All you Need},
  booktitle = {Advances in Neural Information Processing Systems},
  volume    = {30},
  year      = {2017}
}
% A subset of the fields of the NeurIPS proceedings BibTeX, read 2026-12-01 (it leaves pages empty).
```

### Book Chapters vs Edited Collections

**Extract correctly**:
- Chapter: Use `@incollection`
- Whole book: Use `@book`
- Book editor: List in `editor` field
- Chapter author: List in `author` field

### Datasets and Software

**Use @misc** with appropriate fields:

```bibtex
@misc{DatasetName2024,
  author       = {Author, Name},
  title        = {Dataset Title},
  year         = {2024},
  howpublished = {Zenodo},
  doi          = {10.5281/zenodo.123456},
  note         = {Version 1.2}
}
```

## Validation After Extraction

Always validate extracted metadata:

```bash
python scripts/validate_citations.py extracted_refs.bib
```

**Check**:
- All required fields present
- DOI resolves correctly
- Author names formatted consistently
- Year is reasonable (4 digits)
- Journal/publisher names correct
- Page ranges use -- not -
- Special characters handled properly

## Best Practices

### 1. Prefer DOI When Available

DOIs provide:
- Permanent identifier
- Best metadata source
- Publisher-verified information
- Resolvable link

### 2. Verify Automatically Extracted Metadata

Spot-check:
- Author names match publication
- Title matches (including capitalization)
- Year is correct
- Journal name is complete

### 3. Handle Special Characters

**LaTeX special characters**:
- Protect capitalization: `{AlphaFold}`
- Handle accents: `M{\"u}ller` or use Unicode
- Chemical formulas: `H$_2$O` or `\ce{H2O}`

### 4. Use Consistent Citation Keys

**Convention**: `FirstAuthorYEARkeyword`
```
Smith2024protein
Doe2023machine
Johnson2024cancer
```

### 5. Include DOI for Modern Papers

Include a DOI when one has been assigned; publication year does not guarantee one:
```bibtex
doi = {10.1038/nature12345}
```

### 6. Document Source

For non-standard sources, add note:
```bibtex
note = {Preprint, not peer-reviewed}
note = {Technical report}
note = {Dataset accompanying [citation]}
```

## Summary

Metadata extraction workflow:

1. **Identify**: Determine identifier type (DOI, arXiv, URL)
2. **Query**: Use appropriate API (Crossref, DataCite, arXiv)
3. **Extract**: Parse response for required fields
4. **Format**: Create properly formatted BibTeX entry
5. **Validate**: Check completeness and accuracy
6. **Verify**: Spot-check critical citations

**Use scripts** to automate:
- `extract_metadata.py`: Universal extractor
- `doi_to_bibtex.py`: Quick DOI conversion
- `validate_citations.py`: Verify accuracy

**Always validate** extracted metadata before final submission!

