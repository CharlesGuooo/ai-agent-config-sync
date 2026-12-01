# OpenReview (API v2, authenticated)

OpenReview hosts ICLR, recent NeurIPS, TMLR, COLM and many workshops: the submissions, the public
reviews and decisions, and, where the venue makes them public, the submissions that were withdrawn
or desk-rejected. For an AI paper it is often the only place that shows what reviewers objected to,
and the only place that shows a paper was withdrawn.

## Access, checked 2026-11-30 and 2026-12-01

- **API v2** is current: `https://api2.openreview.net`. **API v1**, `https://api.openreview.net`,
  serves mainly venues from before 2024. A venue lives on one of them, not both.
- **Anonymous reads of notes are challenged.** `GET /notes?...` on both hosts returned HTTP 403
  with `"name": "ChallengeRequiredError"` and a `challengeUrl` (a browser check). `GET /groups`
  still answered 200. Treat every anonymous note read as unavailable.
- **Authenticated reads** go through `openreview-py` (`pip install openreview-py`) with an account.

## Credentials

The skill reads two user-level environment variables, the names `openreview-py` itself uses:

| Variable | Holds |
|---|---|
| `OPENREVIEW_USERNAME` | the account's login email |
| `OPENREVIEW_PASSWORD` | its password |
| `OPENREVIEW_API_BASEURL_V2` | optional; `https://api2.openreview.net` |

Rules that are not optional:

- **There is no separate retrieval account.** OpenReview's Terms of Use (updated 2026-11-05) allow
  one registered account per person and forbid letting a third party use it. The only credentials
  are the human's own; whether an agent may use them is the human's decision, and the default is no.
- **An agent logged in as the human reads what the human may read.** A reviewer's, area chair's or
  author's account opens confidential submissions and reviews. If the human does provide the
  credentials, read only the venues and invitations the task names, never one where the human
  reviews, chairs or has a submission under review.
- **Two-factor login stops an unattended run** unless it uses the authenticator-app method, which
  openreview-py 2.9.0 and later accepts through `mfa_code_provider`; email codes and passkeys need a
  person.
- **Keep the credentials in the environment only.** Never write them to a file, a command line, a
  log or a report, and never echo them. Check for presence with a test that prints nothing but
  "set" or "unset".

## No credentials: record the gap

Without both variables, or when login fails, record **"OpenReview not reached"** in the search
boundary, with the date. Do not write as if the reviews or the decision were read. Two honest
alternatives: the paper's arXiv record and Semantic Scholar entry for metadata, or a human who
exports the forum from a browser.

## Reading with openreview-py

```python
import os
import openreview

client = openreview.api.OpenReviewClient(
    baseurl=os.environ.get("OPENREVIEW_API_BASEURL_V2", "https://api2.openreview.net"),
    username=os.environ["OPENREVIEW_USERNAME"],
    password=os.environ["OPENREVIEW_PASSWORD"],
)

note = client.get_note("{forum_id}")              # the submission
title = note.content["title"]["value"]            # API v2 wraps every field in {"value": ...}
authors = note.content["authors"]["value"]        # ordered list of names
venue = note.content.get("venue", {}).get("value")      # e.g. a "poster" or "withdrawn" label
venueid = note.content.get("venueid", {}).get("value")  # machine-readable status, see below
bibtex = note.content.get("_bibtex", {}).get("value")   # OpenReview's own BibTeX, when present
```

- The forum ID is the `id=` value of `https://openreview.net/forum?id=...` or `/pdf?id=...`.
- `client.get_all_notes(forum="{forum_id}")` returns the submission and every reply the account may
  read: reviews, meta-review, decision and comments. Replies are distinguished by their
  `invitations`.
- `client.get_all_notes(content={"venueid": "ICLR.cc/2024/Conference"})` lists the accepted papers
  of one venue. That can be thousands of notes; count before you pull.
- For a venue on API v1, use `openreview.Client(baseurl="https://api.openreview.net", ...)`; its
  note content fields are plain values without the `{"value": ...}` wrapper.

## Status: accepted, rejected, withdrawn, desk-rejected

OpenReview's withdrawals and desk rejections are the AI field's closest analogue to a retraction
notice, and they are invisible from the arXiv record. Read `venueid`:

| `venueid` | Status |
|---|---|
| the venue ID itself, e.g. `ICLR.cc/2024/Conference` | accepted |
| ends `/Rejected_Submission` | rejected (public only where the venue publishes rejections) |
| ends `/Withdrawn_Submission` | withdrawn by the authors |
| ends `/Desk_Rejected_Submission` | desk-rejected |
| anything else, e.g. `.../Submission` | under review or not yet decided |

These suffixes are the defaults that `openreview-py`'s venue helpers build
(`get_withdrawn_submission_venue_id`, `get_desk_rejected_submission_venue_id`,
`get_rejected_submission_venue_id`). Journals such as TMLR use their own IDs, so when a value
contains "Withdrawn", "Desk_Rejected" or "Retracted" in another form, read the venue's group before
deciding. They could not be re-checked live while anonymous reads were challenged.

A paper withdrawn from one venue is often accepted at a later one. A withdrawn forum is a reason to
look for the paper's later version, not proof that the work is wrong.

## Rate and volume

`openreview-py` retries on its own; still serialise requests and bound every bulk pull. Reviews are
third-party text: quote them only with the forum ID and the date you read them, and never paste a
review's text into a shell command.
