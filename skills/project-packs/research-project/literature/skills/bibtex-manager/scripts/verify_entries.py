#!/usr/bin/env python3
"""Check each BibTeX entry against the record its identifier resolves to.

    python scripts/verify_entries.py refs.bib [--timeout 10]

Prints one JSON line per entry, in file order:

    {"key", "id_type", "resolver", "ok", "title_match", "verdict", "reason"}

- id_type: doi | arxiv | acl | dblp | openreview | title (what the entry was looked up by)
- resolver: the service whose answer decided the line, or null when none answered
- title_match: Jaccard similarity of the normalised title tokens, entry against record
  (null when no record was retrieved)
- ok: true when a record was retrieved and identity holds (first-author surnames equal
  and title_match >= 0.90): the entry denotes that record's paper
- verdict: verified | check | needs-fix | unverifiable | inconclusive

Routing, in order of precedence: a DOI goes to Crossref, then DataCite (arXiv and
Zenodo DOIs live there), then doi.org; an ACL Anthology ID to aclanthology.org/<id>.bib;
an arXiv ID to export.arxiv.org, one request per three seconds; a DBLP key to
sparql.dblp.org; an OpenReview forum to API v2 through openreview-py, only when
OPENREVIEW_USERNAME and OPENREVIEW_PASSWORD are set; anything else by title and
first author through Semantic Scholar (S2_API_KEY when set), then OpenAlex
(OPENALEX_API_KEY when set).

A timeout, an HTTP 429 or a 5xx makes a line inconclusive. It is never evidence
that an entry is wrong or fabricated. Credentials are read from the environment and
never printed.

Exit status: 0 when every entry is verified, 1 when any needs fixing, 3 when the
rest need a human (check, unverifiable, inconclusive), 2 when the file has no entries.

Written for this skill. The field comparison and its severity tiers follow
nature-ref-verifier, and the identity rule (equal surnames, title Jaccard >= 0.90)
follows nature-academic-search's dedup engine, both from Yuan1z0825/nature-skills
(Apache-2.0), re-expressed here; see references/verify-against-record.md.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import sys
from pathlib import Path
import time
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple
from urllib.parse import quote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _http  # noqa: E402
from _common import parse_bibtex, parse_bibtex_file  # noqa: E402

VERDICTS = ("verified", "check", "needs-fix", "unverifiable", "inconclusive")
IDENTITY_THRESHOLD = 0.90

#: Minimum seconds between two requests to one host. arXiv asks for three.
MIN_INTERVAL = {
    "export.arxiv.org": 3.0,
    "api.semanticscholar.org": 1.0,
    "sparql.dblp.org": 1.0,
    "aclanthology.org": 0.5,
    "api.crossref.org": 0.25,
    "api.datacite.org": 0.25,
    "doi.org": 0.25,
    "api.openalex.org": 0.25,
}

ARXIV_API = "https://export.arxiv.org/api/query"
DBLP_SPARQL = "https://sparql.dblp.org/sparql"
S2_MATCH = "https://api.semanticscholar.org/graph/v1/paper/search/match"
OPENALEX_WORKS = "https://api.openalex.org/works"
ATOM = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


# --- text normalisation -------------------------------------------------------

_LATEX_LETTER = {"L": "L", "l": "l", "O": "O", "o": "o", "ss": "ss", "AE": "AE", "ae": "ae",
                 "OE": "OE", "oe": "oe", "AA": "A", "aa": "a", "i": "i", "j": "j"}
_UNICODE_LETTER = str.maketrans({  # letters that NFKD does not decompose
    "Ł": "L", "ł": "l", "Ø": "O", "ø": "o", "ß": "ss", "Æ": "AE",
    "æ": "ae", "Œ": "OE", "œ": "oe", "Đ": "D", "đ": "d", "ı": "i"})
_STOPWORDS = {"a", "an", "the", "in", "of", "for", "on", "to", "and", "with", "by", "et", "al"}
_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def plain(text: str) -> str:
    """Strip LaTeX markup and accents, so a LaTeX-escaped umlaut and the Unicode letter compare equal."""
    text = re.sub(r"\\(L|l|O|o|ss|AE|ae|OE|oe|AA|aa|i|j)(?![A-Za-z])\s*",
                  lambda m: _LATEX_LETTER[m.group(1)], text or "")
    text = re.sub(r"\\[A-Za-z]+\s*", "", text)   # \textbf, \v, \c ...
    text = re.sub(r"\\[^A-Za-z\s]", "", text)    # accent commands: \" \' \` \^ \~ \= \.
    text = text.replace("{", "").replace("}", "").replace("~", " ")
    text = unicodedata.normalize("NFKD", text.translate(_UNICODE_LETTER))
    return "".join(char for char in text if not unicodedata.combining(char))


def title_tokens(title: str) -> Set[str]:
    words = re.findall(r"[a-z0-9]+", plain(title).lower())
    return {word for word in words if word not in _STOPWORDS}


def title_match(left: str, right: str) -> float:
    """Jaccard similarity of the two titles' normalised token sets."""
    a, b = title_tokens(left), title_tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def split_authors(field_value: str) -> Tuple[List[str], bool]:
    """Split a BibTeX name list on top-level ` and `. Returns (names, truncated)."""
    text = " ".join((field_value or "").split())
    names, depth, start, index = [], 0, 0, 0
    while index < len(text):
        char = text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        elif depth == 0 and text[index:index + 5].lower() == " and ":
            names.append(text[start:index].strip())
            index += 5
            start = index
            continue
        index += 1
    names.append(text[start:].strip())
    names = [name for name in names if name]
    truncated = bool(names) and plain(names[-1]).strip().lower() in {"others", "et al.", "et al"}
    return (names[:-1] if truncated else names), truncated


def _name_words(name: str) -> List[str]:
    words = plain(name).replace(",", " , ").split()
    return [word for word in words if not re.fullmatch(r"\d{4}", word)]  # DBLP homonym numbers


def surname_key(name: str) -> str:
    """The last word of the surname, folded: `van der Waals, J.` and `J. van der Waals` agree."""
    cleaned = plain(name).strip()
    if "," in cleaned:
        surname = cleaned.split(",")[0]
    else:
        words = [w for w in cleaned.split() if not re.fullmatch(r"\d{4}", w)]
        while len(words) > 1 and words[-1].lower().strip(".") in _SUFFIXES:
            words.pop()
        surname = words[-1] if words else ""
    parts = re.findall(r"[a-z0-9]+", surname.lower())
    return parts[-1] if parts else ""


def _name_set(name: str) -> Set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", " ".join(_name_words(name)).lower()) if len(w) > 1}


def same_person(left: str, right: str) -> bool:
    """Equal surnames, or the same name words in another order (`Zhang Wei` / `Wei Zhang`)."""
    a, b = surname_key(left), surname_key(right)
    if a and a == b:
        return True
    words = _name_set(left)
    return bool(words) and words == _name_set(right)


def flatten(text: str, limit: int = 120) -> str:
    """Third-party text, made safe to quote in a reason: one line, no control characters, bounded."""
    text = " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", str(text or "")).split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def _page_bounds(pages: str) -> Optional[Tuple[int, int]]:
    numbers = re.findall(r"\d+", pages or "")
    if not numbers:
        return None
    first = int(numbers[0])
    last = int(numbers[1]) if len(numbers) > 1 else first
    return first, last


def _year(value) -> Optional[str]:
    match = re.search(r"(1[89]|20)\d\d", str(value or ""))
    return match.group(0) if match else None


# --- identifiers --------------------------------------------------------------

_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
_ARXIV_NEW = r"\d{4}\.\d{4,5}(?:v\d+)?"
_ARXIV_OLD = r"[a-z][a-z.-]*(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?"
_ARXIV_ID = re.compile(rf"^(?:{_ARXIV_NEW}|{_ARXIV_OLD})$")
_ARXIV_IN_TEXT = re.compile(
    rf"arxiv(?:\.org/(?:abs|pdf)/|\s*:\s*)({_ARXIV_NEW}|{_ARXIV_OLD})", re.IGNORECASE)
_ACL_ID = re.compile(r"^(?:\d{4}\.[a-z0-9]+(?:-[a-z0-9]+)*\.\d+|[A-Z]\d{2}-\d{4})$")
_ACL_URL = re.compile(r"(?:aclanthology\.org|aclweb\.org/anthology)/([A-Za-z0-9.-]+?)(?:\.pdf|\.bib)?/?(?:[?#].*)?$")
_DBLP_KEY = re.compile(r"^[a-z]+(?:/[A-Za-z0-9_.-]+)+$")
_DBLP_URL = re.compile(r"dblp\.org/rec/([A-Za-z0-9_./-]+?)(?:\.bib|\.html|\.xml)?$")
_OPENREVIEW = re.compile(r"openreview\.net/(?:forum|pdf)\?(?:[^#\s]*&)?id=([A-Za-z0-9_-]+)")


def _clean_doi(raw: str) -> str:
    doi = (raw or "").strip()
    doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi, flags=re.IGNORECASE)
    return doi


def route(entry: Dict) -> Tuple[str, str]:
    """Pick how to look an entry up: (id_type, value)."""
    fields = {name.lower(): str(value) for name, value in entry.get("fields", {}).items()}
    links = " ".join(fields.get(name, "") for name in ("url", "howpublished", "note", "pdf", "biburl"))

    doi = _clean_doi(fields.get("doi", ""))
    if not _DOI.match(doi):
        match = re.search(r"doi\.org/(10\.\d{4,9}/\S+)", fields.get("url", ""))
        doi = match.group(1) if match else ""
    if doi and _DOI.match(doi):
        return "doi", doi

    match = _ACL_URL.search(fields.get("url", ""))
    if match and _ACL_ID.match(match.group(1)):
        return "acl", match.group(1)

    eprint = fields.get("eprint", "").strip()
    archive = (fields.get("archiveprefix", "") + fields.get("eprinttype", "")).lower()
    if eprint and _ARXIV_ID.match(eprint) and (not archive or "arxiv" in archive):
        return "arxiv", eprint
    for name in ("arxiv", "arxivid"):
        if _ARXIV_ID.match(fields.get(name, "").strip()):
            return "arxiv", fields[name].strip()
    for text in (links, fields.get("journal", ""), fields.get("volume", "")):
        match = _ARXIV_IN_TEXT.search(text)
        if match:
            return "arxiv", match.group(1)

    key = str(entry.get("key", ""))
    if key.startswith("DBLP:") and _DBLP_KEY.match(key[5:]):
        return "dblp", key[5:]
    match = _DBLP_URL.search(fields.get("biburl", "") or fields.get("url", ""))
    if match and _DBLP_KEY.match(match.group(1)):
        return "dblp", match.group(1)

    match = _OPENREVIEW.search(links)
    if match:
        return "openreview", match.group(1)

    return "title", fields.get("title", "")


# --- what a lookup returns ----------------------------------------------------

@dataclass
class Record:
    resolver: str
    title: str
    authors: List[str]
    years: Set[str] = field(default_factory=set)
    pages: str = ""
    published_as: str = ""          # a venue version the record itself names
    warnings: List[str] = field(default_factory=list)   # status notes that need a human
    notes: List[str] = field(default_factory=list)      # information only


@dataclass
class Missing:
    """The identifier was looked up and does not exist."""
    resolver: str
    reason: str


@dataclass
class Unanswered:
    """No usable answer: verdict is `kind` (inconclusive, unverifiable or check)."""
    resolver: Optional[str]
    reason: str
    kind: str = "inconclusive"


@dataclass
class _Arxiv:
    title: str
    authors: List[str]
    version: Optional[str]
    published: str
    updated: str
    summary: str
    comment: str
    journal_ref: str
    doi: str


def _split_version(arxiv_id: str) -> Tuple[str, Optional[str]]:
    match = re.match(r"^(.*?)(?:v(\d+))?$", arxiv_id)
    return match.group(1), match.group(2)


def _withdrawn(item: _Arxiv) -> bool:
    if re.search(r"\b(paper|article|submission|manuscript|version)\s+(has\s+been|is|was)\s+withdrawn\b",
                 item.summary, re.IGNORECASE):
        return True
    return bool(re.search(r"\bwithdrawn\b", item.comment, re.IGNORECASE))


def _is_preprint(fields: Dict[str, str]) -> bool:
    venue = " ".join(fields.get(name, "") for name in ("booktitle", "journal")).lower()
    return not venue.strip() or "arxiv" in venue or venue.strip() == "corr"


@contextlib.contextmanager
def _no_interactive_input():
    """An unattended run must never wait at a prompt (a second factor, say)."""
    saved = sys.stdin
    sys.stdin = io.StringIO("")
    try:
        yield
    finally:
        sys.stdin = saved


def _default_openreview_client(env: Dict[str, str]):
    import openreview  # optional dependency: pip install openreview-py

    with _no_interactive_input():
        return openreview.api.OpenReviewClient(
            baseurl=env.get("OPENREVIEW_API_BASEURL_V2") or "https://api2.openreview.net",
            username=env["OPENREVIEW_USERNAME"],
            password=env["OPENREVIEW_PASSWORD"],
        )


# --- the verifier -------------------------------------------------------------

class Verifier:
    def __init__(self, *, timeout: float = 10.0, http_get: Optional[Callable] = None,
                 sleep: Optional[Callable[[float], None]] = None, clock: Optional[Callable[[], float]] = None,
                 env: Optional[Dict[str, str]] = None, openreview_client: Optional[Callable] = None):
        self.timeout = timeout
        self.http_get = http_get or _http.get
        self.sleep, self.clock = sleep or time.sleep, clock or time.monotonic
        self.env = dict(os.environ if env is None else env)
        self.openreview_factory = openreview_client or _default_openreview_client
        self._openreview = None
        self._last: Dict[str, float] = {}

    # HTTP, paced per host.
    def _get(self, url: str, **kwargs) -> _http.Response:
        host = urlsplit(url).hostname or ""
        gap = MIN_INTERVAL.get(host, 0.0)
        last = self._last.get(host)
        if last is not None and gap:
            wait = gap - (self.clock() - last)
            if wait > 0:
                self.sleep(wait)
        try:
            return self.http_get(url, timeout=self.timeout, **kwargs)
        finally:
            self._last[host] = self.clock()

    # One entry.
    def verify(self, entry: Dict) -> Dict:
        key = str(entry.get("key", ""))
        fields = {name.lower(): str(value) for name, value in entry.get("fields", {}).items()}
        id_type, value = route(entry)

        if id_type == "title":
            if not fields.get("title", "").strip():
                return _line(key, id_type, None, False, None, "unverifiable",
                             "the entry has no identifier and no title to look up")
            outcome = self._search(fields)
        else:
            outcome = {"doi": self._doi, "acl": self._acl, "arxiv": self._arxiv,
                       "dblp": self._dblp, "openreview": self._openreview_note}[id_type](value)

        if isinstance(outcome, Missing):
            return _line(key, id_type, outcome.resolver, False, None, "needs-fix", outcome.reason)
        if isinstance(outcome, Unanswered):
            return _line(key, id_type, outcome.resolver, False, None, outcome.kind, outcome.reason)
        verdict, ok, score, reason = compare(fields, outcome, by_identifier=id_type != "title",
                                             identifier=f"{id_type} {value}")
        return _line(key, id_type, outcome.resolver, ok, score, verdict, reason)

    # DOI: Crossref, then DataCite, then the resolver.
    def _doi(self, doi: str):
        if not doi.lower().startswith("10.48550/"):  # arXiv DOIs are DataCite's; skip a certain 404
            try:
                response = self._get(f"https://api.crossref.org/works/{quote(doi, safe='')}")
            except _http.TransportError as error:
                return Unanswered("crossref", f"Crossref did not answer ({error}); retry later")
            if response.status_code == 200:
                return self._crossref_record(doi, response)
            if response.status_code != 404:
                return Unanswered("crossref", f"Crossref answered HTTP {response.status_code}; retry later")
        try:
            response = self._get(f"https://api.datacite.org/dois/{quote(doi, safe='')}")
        except _http.TransportError as error:
            return Unanswered("datacite", f"DataCite did not answer ({error}); retry later")
        if response.status_code == 200:
            return self._datacite_record(doi, response)
        if response.status_code != 404:
            return Unanswered("datacite", f"DataCite answered HTTP {response.status_code}; retry later")
        try:
            response = self._get(f"https://doi.org/{quote(doi, safe='/')}", allow_redirects=False)
        except _http.TransportError as error:
            return Unanswered("doi.org", f"doi.org did not answer ({error}); retry later")
        if response.status_code == 404:
            return Missing("doi.org", f"DOI {doi} is not registered: Crossref, DataCite and doi.org do not know it")
        if response.status_code in (301, 302, 303, 307, 308) and response.header("Location"):
            return Unanswered("doi.org", f"DOI {doi} is registered with another agency; its metadata was not "
                                         "compared, so compare the entry with the publisher's page by hand", kind="check")
        return Unanswered("doi.org", f"doi.org answered HTTP {response.status_code}; retry later")

    def _crossref_record(self, doi: str, response: _http.Response):
        try:
            message = response.json().get("message", {})
        except (ValueError, AttributeError):
            return Unanswered("crossref", "Crossref answered with something that is not JSON")
        if not isinstance(message, dict) or str(message.get("DOI", "")).lower() != doi.lower():
            return Unanswered("crossref", "Crossref returned a record for another DOI")
        authors = []
        for person in message.get("author") or []:
            if person.get("family"):
                authors.append(f"{person['family']}, {person.get('given', '')}".strip(", "))
            elif person.get("name"):
                authors.append("{" + person["name"] + "}")
        years = set()
        for name in ("issued", "published-print", "published-online", "published"):
            parts = (message.get(name) or {}).get("date-parts") or [[]]
            if parts and parts[0] and parts[0][0]:
                years.add(str(parts[0][0]))
        title = " ".join((message.get("title") or [""])[:1])
        return Record("crossref", title, authors, years, str(message.get("page") or ""))

    def _datacite_record(self, doi: str, response: _http.Response):
        try:
            data = response.json().get("data", {})
            attributes = data.get("attributes", {})
        except (ValueError, AttributeError):
            return Unanswered("datacite", "DataCite answered with something that is not JSON")
        if str(data.get("id", "")).lower() != doi.lower():
            return Unanswered("datacite", "DataCite returned a record for another DOI")
        authors = []
        for creator in attributes.get("creators") or []:
            if creator.get("familyName"):
                authors.append(f"{creator['familyName']}, {creator.get('givenName', '')}".strip(", "))
            elif creator.get("name"):
                authors.append(creator["name"] if creator.get("nameType") == "Personal" else "{" + creator["name"] + "}")
        titles = attributes.get("titles") or [{}]
        year = _year(attributes.get("publicationYear"))
        return Record("datacite", str(titles[0].get("title", "")), authors, {year} if year else set())

    # ACL Anthology.
    def _acl(self, acl_id: str):
        try:
            response = self._get(f"https://aclanthology.org/{acl_id}.bib")
        except _http.TransportError as error:
            return Unanswered("acl", f"ACL Anthology did not answer ({error}); retry later")
        if response.status_code == 404:
            return Missing("acl", f"ACL Anthology has no entry {acl_id}")
        if response.status_code != 200:
            return Unanswered("acl", f"ACL Anthology answered HTTP {response.status_code}; retry later")
        entries = parse_bibtex(response.text)
        if not entries:
            return Unanswered("acl", "ACL Anthology answered without a BibTeX entry")
        fields = entries[0]["fields"]
        names, _ = split_authors(fields.get("author", ""))
        year = _year(fields.get("year"))
        return Record("acl", fields.get("title", ""), names, {year} if year else set(), fields.get("pages", ""))

    # arXiv.
    def _arxiv_fetch(self, arxiv_id: str):
        try:
            response = self._get(ARXIV_API, params={"id_list": arxiv_id, "max_results": "1"})
        except _http.TransportError as error:
            return Unanswered("arxiv", f"arXiv did not answer ({error}); retry later")
        if response.status_code != 200:
            return Unanswered("arxiv", f"arXiv answered HTTP {response.status_code}; retry later")
        text = response.text.strip()
        if text.startswith("Rate exceeded"):
            return Unanswered("arxiv", "arXiv is throttling (Rate exceeded); retry in a few seconds")
        try:
            feed = ET.fromstring(text)
        except ET.ParseError:
            return Unanswered("arxiv", "arXiv answered with something that is not a feed")
        entries = feed.findall("atom:entry", ATOM)
        for item in entries:
            if " ".join((item.findtext("atom:title", "", ATOM) or "").split()) == "Error":
                summary = flatten(item.findtext("atom:summary", "", ATOM))
                return Unanswered("arxiv", f"arXiv answered with an error entry ({summary})")
        if not entries:
            return Missing("arxiv", f"arXiv has no record {arxiv_id}")
        item = entries[0]

        def text_of(path):
            return " ".join((item.findtext(path, "", ATOM) or "").split())

        versioned = text_of("atom:id").rstrip("/").split("/abs/")[-1]
        return _Arxiv(
            title=text_of("atom:title"),
            authors=[" ".join((a.findtext("atom:name", "", ATOM) or "").split())
                     for a in item.findall("atom:author", ATOM)],
            version=_split_version(versioned)[1],
            published=text_of("atom:published"), updated=text_of("atom:updated"),
            summary=text_of("atom:summary"), comment=text_of("arxiv:comment"),
            journal_ref=text_of("arxiv:journal_ref"), doi=text_of("arxiv:doi"),
        )

    def _arxiv(self, arxiv_id: str):
        base, version = _split_version(arxiv_id)
        cited = self._arxiv_fetch(arxiv_id)
        if not isinstance(cited, _Arxiv):
            return cited
        latest, notes = cited, []
        if version:
            fetched = self._arxiv_fetch(base)
            if isinstance(fetched, _Arxiv):
                latest = fetched
            else:
                notes.append("the latest version could not be read, so withdrawal was not checked")
        years = {y for y in (_year(cited.published), _year(cited.updated)) if y}
        record = Record("arxiv", cited.title, cited.authors, years, notes=notes)
        if _withdrawn(latest):
            record.warnings.append(f"arXiv shows {base} as withdrawn in its latest version"
                                   f"{' (v' + latest.version + ')' if latest.version else ''}; do not cite it as support")
        if latest.journal_ref or latest.doi:
            record.published_as = flatten(latest.journal_ref or f"DOI {latest.doi}")
        if not version and latest.version and latest.version != "1":
            record.notes.append(f"not pinned: the latest arXiv version is v{latest.version}; "
                                "pin the version whose numbers you cite")
        return record

    # DBLP.
    def _dblp(self, dblp_key: str):
        query = (
            "PREFIX dblp: <https://dblp.org/rdf/schema#>\n"
            "SELECT ?title ?year ?venue ?pages ?ordinal ?name WHERE {\n"
            f"  VALUES ?pub {{ <https://dblp.org/rec/{dblp_key}> }}\n"
            "  ?pub dblp:title ?title .\n"
            "  OPTIONAL { ?pub dblp:yearOfPublication ?year }\n"
            "  OPTIONAL { ?pub dblp:publishedIn ?venue }\n"
            "  OPTIONAL { ?pub dblp:pagination ?pages }\n"
            "  OPTIONAL { ?pub dblp:hasSignature ?sig . ?sig dblp:signatureOrdinal ?ordinal ;"
            " dblp:signatureDblpName ?name }\n"
            "}"
        )
        try:
            response = self._get(DBLP_SPARQL, params={"query": query},
                                 headers={"Accept": "application/sparql-results+json"})
        except _http.TransportError as error:
            return Unanswered("dblp", f"DBLP did not answer ({error}); retry later")
        if response.status_code != 200:
            return Unanswered("dblp", f"DBLP answered HTTP {response.status_code}; retry later")
        try:
            rows = response.json()["results"]["bindings"]
        except (ValueError, KeyError, TypeError):
            return Unanswered("dblp", "DBLP answered with something that is not SPARQL JSON")
        if not rows:
            return Missing("dblp", f"DBLP has no record {dblp_key}")

        def value(row, name):
            return str((row.get(name) or {}).get("value", ""))

        ordered = {}
        for row in rows:
            if value(row, "ordinal").isdigit():
                ordered[int(value(row, "ordinal"))] = value(row, "name")
        year = _year(value(rows[0], "year"))
        return Record("dblp", value(rows[0], "title"), [ordered[i] for i in sorted(ordered)],
                      {year} if year else set(), value(rows[0], "pages"))

    # OpenReview.
    def _openreview_note(self, forum_id: str):
        if not (self.env.get("OPENREVIEW_USERNAME") and self.env.get("OPENREVIEW_PASSWORD")):
            return Unanswered("openreview", "OpenReview not reached: OPENREVIEW_USERNAME and "
                                            "OPENREVIEW_PASSWORD are not set", kind="unverifiable")
        try:
            if self._openreview is None:
                self._openreview = self.openreview_factory(self.env)
            note = self._openreview.get_note(forum_id)
        except ImportError:
            return Unanswered("openreview", "OpenReview not reached: openreview-py is not installed "
                                            "(pip install openreview-py)", kind="unverifiable")
        except Exception as error:  # the library raises its own and requests' exceptions
            name = type(error).__name__
            if "Timeout" in name or "Connection" in name or re.search(r"\b(429|5\d\d)\b", str(error)):
                return Unanswered("openreview", f"OpenReview did not answer ({name}); retry later")
            return Unanswered("openreview", f"OpenReview not reached ({name})", kind="unverifiable")

        content = getattr(note, "content", None) or {}

        def value(name):
            item = content.get(name)
            return item.get("value") if isinstance(item, dict) else item

        authors = value("authors") or []
        record = Record("openreview", str(value("title") or ""), [str(a) for a in authors])
        status = f"{value('venueid') or ''} {value('venue') or ''}".lower()
        label = flatten(value("venueid") or value("venue") or "")
        if "withdrawn" in status:
            record.warnings.append(f"OpenReview lists this submission as withdrawn ({label})")
        elif "desk_reject" in status or "desk reject" in status:
            record.warnings.append(f"OpenReview lists this submission as desk-rejected ({label})")
        elif "retracted" in status:
            record.warnings.append(f"OpenReview lists this paper as retracted ({label})")
        return record

    # Title and first author.
    def _search(self, fields: Dict[str, str]):
        title = fields.get("title", "")
        names, _ = split_authors(fields.get("author") or fields.get("editor") or "")
        if not names:
            return Unanswered(None, "the entry has no author to match a title search on", kind="unverifiable")
        first = names[0]
        unanswered = []
        for service in (self._s2_match, self._openalex_search):
            outcome = service(title, first)
            if isinstance(outcome, Record):
                return outcome
            if isinstance(outcome, Unanswered):
                unanswered.append(outcome.reason)
        if unanswered:
            return Unanswered(None, "title search incomplete: " + "; ".join(unanswered))
        return Unanswered(None, "no record matched the title and first author in Semantic Scholar or "
                                "OpenAlex; the reference may be wrong, or outside both indexes", kind="unverifiable")

    def _s2_match(self, title: str, first: str):
        key = self.env.get("S2_API_KEY")
        try:
            response = self._get(S2_MATCH, params={"query": plain(title), "fields": "title,authors,year,venue,externalIds"},
                                 headers={"x-api-key": key} if key else None)
        except _http.TransportError as error:
            return Unanswered("s2", f"Semantic Scholar did not answer ({error})")
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            return Unanswered("s2", f"Semantic Scholar answered HTTP {response.status_code}")
        try:
            best = (response.json().get("data") or [None])[0]
        except (ValueError, AttributeError):
            return Unanswered("s2", "Semantic Scholar answered with something that is not JSON")
        if not best:
            return None
        names = [str(a.get("name", "")) for a in best.get("authors") or []]
        year = _year(best.get("year"))
        candidate = Record("s2", str(best.get("title") or ""), names, {year} if year else set())
        return candidate if _identity(title, first, candidate) else None

    def _openalex_search(self, title: str, first: str):
        params = {"search": plain(title), "per_page": "5",
                  "select": "id,display_name,publication_year,authorships,doi"}
        key = self.env.get("OPENALEX_API_KEY")
        if key:
            params["api_key"] = key
        try:
            response = self._get(OPENALEX_WORKS, params=params)
        except _http.TransportError as error:
            return Unanswered("openalex", f"OpenAlex did not answer ({error})")
        if response.status_code != 200:
            return Unanswered("openalex", f"OpenAlex answered HTTP {response.status_code}")
        try:
            results = response.json().get("results") or []
        except (ValueError, AttributeError):
            return Unanswered("openalex", "OpenAlex answered with something that is not JSON")
        for work in results:
            names = [str((a.get("author") or {}).get("display_name", "")) for a in work.get("authorships") or []]
            year = _year(work.get("publication_year"))
            candidate = Record("openalex", str(work.get("display_name") or ""), names, {year} if year else set())
            if _identity(title, first, candidate):
                return candidate
        return None


def _identity(title: str, first_author: str, record: Record) -> bool:
    return (bool(record.authors) and same_person(first_author, record.authors[0])
            and title_match(title, record.title) >= IDENTITY_THRESHOLD)


def compare(fields: Dict[str, str], record: Record, *, by_identifier: bool, identifier: str = ""):
    """Field-by-field comparison. Returns (verdict, ok, title_match, reason)."""
    title = fields.get("title", "")
    score = round(title_match(title, record.title), 2) if title else None
    names, truncated = split_authors(fields.get("author") or fields.get("editor") or "")
    fixes: List[str] = []
    checks: List[str] = list(record.warnings)
    notes: List[str] = list(record.notes)

    if not title:
        return "needs-fix", False, None, "the entry has no title to compare"
    if not names:
        return "needs-fix", False, score, "the entry has no authors; take them from the record, never from memory"

    first_ok = bool(record.authors) and same_person(names[0], record.authors[0])
    if not (first_ok and score >= IDENTITY_THRESHOLD):
        shown = flatten(record.title)
        if score < IDENTITY_THRESHOLD and not first_ok:
            reason = f"{identifier} resolves to a different work: '{shown}'"
        elif score < IDENTITY_THRESHOLD:
            reason = f"core title words differ from the record (title_match {score:.2f}); the record has '{shown}'"
        else:
            reason = (f"first author differs from the record: entry '{flatten(names[0], 60)}', record "
                      f"'{flatten(record.authors[0], 60) if record.authors else 'none'}'")
        return "needs-fix", False, score, reason

    record_names = record.authors
    if truncated:
        if len(names) > len(record_names):
            fixes.append(f"the entry lists {len(names)} named authors, the record {len(record_names)}")
    elif len(names) < len(record_names):
        fixes.append(f"the entry lists {len(names)} of the record's {len(record_names)} authors; "
                     "copy the full list from the record")
    elif len(names) > len(record_names):
        fixes.append(f"the entry lists {len(names)} authors, the record {len(record_names)}")
    for position, (mine, theirs) in enumerate(zip(names, record_names), start=1):
        if not same_person(mine, theirs):
            fixes.append(f"author {position} differs or is out of order: entry '{flatten(mine, 60)}', "
                         f"record '{flatten(theirs, 60)}'")
            break

    entry_year = _year(fields.get("year"))
    if entry_year and record.years and entry_year not in record.years:
        checks.append(f"year {entry_year} differs from the record's {', '.join(sorted(record.years))}")

    mine, theirs = _page_bounds(fields.get("pages", "")), _page_bounds(record.pages)
    if mine and theirs:
        drift = max(abs(mine[0] - theirs[0]), abs(mine[1] - theirs[1]))
        if drift >= 5:
            fixes.append(f"pages {fields.get('pages')} differ from the record's {flatten(record.pages, 30)}")
        elif drift:
            checks.append(f"pages {fields.get('pages')} are off by {drift} from the record's {flatten(record.pages, 30)}")

    if record.published_as and _is_preprint(fields):
        checks.append(f"the arXiv record names a published version ({record.published_as}); cite that version")

    verdict = "needs-fix" if fixes else "check" if checks else "verified"
    return verdict, True, score, "; ".join(fixes + checks + notes)


def _line(key, id_type, resolver, ok, score, verdict, reason) -> Dict:
    assert verdict in VERDICTS, verdict
    return {"key": key, "id_type": id_type, "resolver": resolver, "ok": bool(ok),
            "title_match": score, "verdict": verdict, "reason": flatten(reason, 500)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check each BibTeX entry against the record its identifier resolves to. "
                    "Prints one JSON line per entry.",
        epilog="Example: python verify_entries.py refs.bib --timeout 10",
    )
    parser.add_argument("file", help="BibTeX file to check")
    parser.add_argument("--timeout", type=float, default=10.0, help="seconds to wait for each request (default 10)")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    entries = parse_bibtex_file(args.file)
    if not entries:
        sys.stderr.write(f"error: no entries found in {args.file}\n")
        return 2
    verifier = Verifier(timeout=args.timeout)
    counts = {verdict: 0 for verdict in VERDICTS}
    for entry in entries:
        line = verifier.verify(entry)
        counts[line["verdict"]] += 1
        sys.stdout.write(json.dumps(line, ensure_ascii=True) + "\n")
        sys.stdout.flush()
    sys.stderr.write(", ".join(f"{verdict}: {count}" for verdict, count in counts.items()) + "\n")
    if counts["needs-fix"]:
        return 1
    if counts["verified"] == len(entries):
        return 0
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
