# Versions, withdrawals and artifacts

Four things every AI paper's bibliography meets that a journal-centred citation guide does not
cover: the preprint that became a conference paper, the arXiv version a number came from, the paper
that was withdrawn, and the model, dataset or code that has no fixed edition unless you give it one.

## 1. Upgrade a preprint to its archival version

In AI the conference paper is usually the archival version. When a preprint you cite was later
accepted at a venue, cite the venue version: it is the one reviewers check, its numbers can differ
from the preprint's, and the venue supplies its own BibTeX.

1. **Ask arXiv.** The record's `arxiv:journal_ref` and `arxiv:doi` name a published version, but
   authors fill them in themselves and most AI papers leave them empty. Their absence proves
   nothing.
2. **Ask Semantic Scholar** for the arXiv ID:

   ```bash
   curl -s -H "x-api-key: $S2_API_KEY" \
     "https://api.semanticscholar.org/graph/v1/paper/ARXIV:1810.04805?fields=title,year,venue,publicationVenue,externalIds"
   ```

   `venue` names where it appeared; `externalIds` may carry `ACL`, `DOI` and `DBLP`. The keys can
   point at different versions: for BERT on 2026-12-01, `ACL` and `DOI` named the NAACL paper while
   `DBLP` named the arXiv record (`journals/corr/abs-1810-04805`).
3. **Ask DBLP for every version with that title.** The exact-title SPARQL query in paper-lookup's
   `references/dblp.md` returned both `conf/naacl/DevlinCLT19` and `journals/corr/abs-1810-04805`
   for BERT. A paper whose only DBLP record sits under `journals/corr` has no archival version DBLP
   knows of.
4. **Take the venue's own BibTeX** (paper-lookup's `references/proceedings.md`: ACL Anthology,
   NeurIPS, PMLR, CVF, JMLR, OpenReview, or the DOI), then run `scripts/verify_entries.py` on it.
5. **Keep the preprint only for what is only in it**, such as an appendix or a result the venue
   version dropped. Then cite the preprint with its version pinned, as its own entry.

A journal paper that extends a conference paper (TPAMI, JMLR) is a different publication. Cite the
one you read, and never merge the two into one entry.

## 2. Pin the arXiv version you quote

Numbers, tables and titles change between arXiv versions: "Attention Is All You Need" reported
41.0 BLEU on English-French in v1 and 41.8 in the latest version. A number in your paper belongs to
one version, so the entry names it:

```bibtex
@misc{Vaswani2017v1,
  author        = {Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob and
                   Jones, Llion and Gomez, Aidan N. and Kaiser, Lukasz and Polosukhin, Illia},
  title         = {Attention Is All You Need},
  year          = {2017},
  eprint        = {1706.03762v1},
  archiveprefix = {arXiv},
  primaryclass  = {cs.CL},
  howpublished  = {arXiv:1706.03762v1}
}
```

The author list is the arXiv record's, read on 2026-12-01. `verify_entries.py` checks that the
pinned version exists, compares the entry with that version, and reads the latest version as well.
For an unpinned entry it notes the latest version, so you can pin the one you read.

## 3. Catch withdrawn, desk-rejected and retracted work

| Where | What it looks like | How to see it |
|---|---|---|
| arXiv | the ID stays; the latest version's abstract becomes a notice such as "This paper has been withdrawn ...", and the comment usually says "withdrawn". Earlier versions still show the original abstract | read the latest version, not only the one you cite (`verify_entries.py` does) |
| OpenReview | the submission's `venueid` ends in `Withdrawn_Submission` or `Desk_Rejected_Submission` | an authenticated read (paper-lookup's `references/openreview.md`); without credentials the status is unknown, and the search boundary says so |
| DOI venues | a Crossref retraction or correction notice whose `update-to` names the affected DOI | paper-lookup's Crossref retraction search; the publisher's page when it matters |

A withdrawn or retracted paper is not cited as support. If you discuss it, say that it was
withdrawn or retracted, and when. A paper withdrawn from one venue often appears later at another:
look for that version before dropping the reference. When no notice is found, write "no notice
found in the sources checked", not "not withdrawn".

## 4. Cite models, datasets and code at a pinned revision

A Hub repository, a GitHub branch and a Zenodo concept DOI all move. A citation that a reader can
reproduce names the exact revision you used. If the project keeps records of its runs, the
revision in the citation is the one the run recorded.

| Artifact | The fixed revision | How to read it |
|---|---|---|
| Hugging Face model | the commit `sha` | `curl -s https://huggingface.co/api/models/{repo_id}` returns `sha` (on 2026-12-01, `86b5e0934494bd15c9632b12f734a8a67f723594` for `google-bert/bert-base-uncased`); in Python, `huggingface_hub.HfApi().model_info(repo_id).sha` |
| Hugging Face dataset | the commit `sha` | `curl -s https://huggingface.co/api/datasets/{repo_id}` (on 2026-12-01, `7b6d24c440a36b6815f21b70d25016731768db1f` for `rajpurkar/squad`) |
| Code on GitHub | the commit SHA | `git rev-parse HEAD` in the checkout you ran, or `curl -s https://api.github.com/repos/{owner}/{repo}/commits/{branch}` (`sha`; 60 unauthenticated requests an hour). A tag can be moved; a commit cannot |
| Zenodo deposit | the **version** DOI | each version has its own DOI; the concept DOI always resolves to the newest version, so it is the wrong one to cite for what you ran |

Write the revision into the entry and the URL (`.../tree/{sha}`):

```bibtex
@misc{bert-base-uncased-86b5e09,
  author       = {{google-bert}},
  title        = {google-bert/bert-base-uncased},
  year         = {2024},
  howpublished = {Hugging Face model repository, revision 86b5e0934494bd15c9632b12f734a8a67f723594},
  url          = {https://huggingface.co/google-bert/bert-base-uncased/tree/86b5e0934494bd15c9632b12f734a8a67f723594}
}
```

- The author is the record's owner (the Hub namespace), and the year is the revision's date
  (`lastModified`), unless the model or dataset card asks to be cited another way. Cite the paper
  that introduced the model or dataset as its own entry, from its own record.
- Prefer the artifact's own citation request where it has one: a `CITATION.cff` in the repository,
  or the BibTeX block in the model or dataset card. Add the revision to it.
- `@software` exists in biblatex and in recent BibTeX styles; when the venue's style lacks it, use
  `@misc` as above.

## Sources

Written here. The idea of pinning a Hub artifact to its commit also appears in K-Dense's
hugging-science skill (MIT), which is outside this pack's scope; no text is taken from it.
