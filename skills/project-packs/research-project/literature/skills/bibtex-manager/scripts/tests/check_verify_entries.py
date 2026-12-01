"""Offline tests for scripts/verify_entries.py.

Every network answer here is a recorded fixture (captured 2026-12-01 from the
live services unless a test says otherwise) served by a stubbed HTTP layer, so
nothing opens a socket. The OpenReview cases use a fake client because anonymous
OpenReview reads were challenged when the fixtures were recorded; their note
shape follows openreview-py's documented API v2 content (`{"value": ...}`).

The contract under test:

- one JSON line per entry with exactly the keys
  key, id_type, resolver, ok, title_match, verdict, reason;
- verdict is one of verified | check | needs-fix | unverifiable | inconclusive;
- a timeout, a 429 or a 5xx is inconclusive, never a judgement on the entry;
- identity needs equal first-author surnames and title Jaccard >= 0.90.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

SCRIPTS = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import _http  # noqa: E402
import verify_entries as ve  # noqa: E402

KEYS = ["key", "id_type", "resolver", "ok", "title_match", "verdict", "reason"]


def fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def reply(status: int, body: bytes | str = b"", headers: dict | None = None) -> _http.Response:
    if isinstance(body, str):
        body = body.encode("utf-8")
    return _http.Response(status, headers or {}, body, "")


class FakeHttp:
    """Serve recorded answers by URL prefix, in order, and remember every call."""

    def __init__(self, routes):
        self.routes = [(prefix, list(answers) if isinstance(answers, list) else [answers]) for prefix, answers in routes]
        self.calls = []

    def __call__(self, url, *, params=None, headers=None, timeout=10.0, allow_redirects=True):
        self.calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {}),
                           "timeout": timeout, "allow_redirects": allow_redirects})
        for prefix, answers in self.routes:
            if url.startswith(prefix):
                answer = answers.pop(0) if len(answers) > 1 else answers[0]
                if isinstance(answer, Exception):
                    raise answer
                return answer
        raise AssertionError(f"unexpected request to {url}")


class FakeClock:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def verifier(routes, env=None, openreview_client=None, timeout=10.0):
    http = FakeHttp(routes)
    clock = FakeClock()
    v = ve.Verifier(timeout=timeout, http_get=http, sleep=clock.sleep, clock=clock.clock,
                    env=env or {}, openreview_client=openreview_client)
    return v, http, clock


def entry(key, entry_type="article", **fields):
    return {"key": key, "type": entry_type, "fields": dict(fields)}


BERT_AUTHORS = "Devlin, Jacob and Chang, Ming-Wei and Lee, Kenton and Toutanova, Kristina"
BERT_TITLE = "{BERT}: Pre-training of Deep Bidirectional Transformers for Language Understanding"
ATTENTION_AUTHORS = (
    "Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob and Jones, Llion and "
    "Gomez, Aidan N. and Kaiser, {\\L}ukasz and Polosukhin, Illia"
)


class TitleAndNameTests(unittest.TestCase):
    def test_case_punctuation_braces_and_stopwords_do_not_count(self) -> None:
        self.assertEqual(ve.title_match("Attention Is All You Need", "Attention is All you Need."), 1.0)
        self.assertEqual(ve.title_match(BERT_TITLE, "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding"), 1.0)
        self.assertEqual(ve.title_match("The Transformer", "Transformer"), 1.0)

    def test_different_titles_score_low(self) -> None:
        self.assertLess(ve.title_match("Attention Is All You Need", BERT_TITLE), 0.2)
        self.assertLess(ve.title_match("BERT", BERT_TITLE), 0.9)

    def test_an_empty_title_scores_zero(self) -> None:
        self.assertEqual(ve.title_match("", "Attention Is All You Need"), 0.0)

    def test_surname_forms_agree(self) -> None:
        pairs = [
            ("Vaswani, Ashish", "Ashish Vaswani"),
            ("Kaiser, {\\L}ukasz", "Lukasz Kaiser"),
            ('M{\\"u}ller, Hans', "Hans Müller"),
            ("Li, Wei", "Wei Li 0001"),
            ("van der Waals, Johannes", "Johannes van der Waals"),
            ("Devlin, Jacob", "J. Devlin"),
            ("Zhang, Wei", "Zhang Wei"),
            ("{OpenAI}", "OpenAI"),
            ("King, Jr., Martin Luther", "Martin Luther King Jr."),
        ]
        for left, right in pairs:
            with self.subTest(left=left, right=right):
                self.assertTrue(ve.same_person(left, right))

    def test_different_people_differ(self) -> None:
        self.assertFalse(ve.same_person("Smith, John", "Jacob Devlin"))
        self.assertFalse(ve.same_person("", "Jacob Devlin"))

    def test_bibtex_author_lists_split_at_top_level_and(self) -> None:
        names, truncated = ve.split_authors("Devlin, Jacob  and\n   Chang, Ming-Wei and {Barnes and Noble} and others")
        self.assertEqual(names, ["Devlin, Jacob", "Chang, Ming-Wei", "{Barnes and Noble}"])
        self.assertTrue(truncated)


class RoutingTests(unittest.TestCase):
    def route(self, **fields):
        key = fields.pop("key", "k")
        return ve.route(entry(key, **fields))

    def test_a_doi_wins_over_everything_else(self) -> None:
        self.assertEqual(
            self.route(doi="https://doi.org/10.18653/v1/N19-1423", eprint="1810.04805", archiveprefix="arXiv"),
            ("doi", "10.18653/v1/N19-1423"),
        )

    def test_arxiv_identifiers(self) -> None:
        self.assertEqual(self.route(eprint="1810.04805", archiveprefix="arXiv"), ("arxiv", "1810.04805"))
        self.assertEqual(self.route(journal="arXiv preprint arXiv:1810.04805"), ("arxiv", "1810.04805"))
        self.assertEqual(self.route(url="https://arxiv.org/abs/1706.03762v1"), ("arxiv", "1706.03762v1"))
        self.assertEqual(self.route(eprint="hep-th/9901001", eprinttype="arxiv"), ("arxiv", "hep-th/9901001"))

    def test_acl_anthology_identifiers(self) -> None:
        self.assertEqual(self.route(url="https://aclanthology.org/N19-1423/"), ("acl", "N19-1423"))
        self.assertEqual(self.route(url="https://aclanthology.org/2023.acl-long.1.pdf"), ("acl", "2023.acl-long.1"))

    def test_dblp_keys(self) -> None:
        self.assertEqual(self.route(key="DBLP:conf/nips/VaswaniSPUJGKP17"), ("dblp", "conf/nips/VaswaniSPUJGKP17"))
        self.assertEqual(self.route(biburl="https://dblp.org/rec/conf/iclr/DosovitskiyB0WZ21.bib"),
                         ("dblp", "conf/iclr/DosovitskiyB0WZ21"))

    def test_openreview_forum(self) -> None:
        self.assertEqual(self.route(url="https://openreview.net/forum?id=YicbFdNTTy"), ("openreview", "YicbFdNTTy"))

    def test_no_identifier_falls_back_to_the_title(self) -> None:
        self.assertEqual(self.route(title="Some Title"), ("title", "Some Title"))

    def test_identifier_like_text_that_is_not_one_is_ignored(self) -> None:
        self.assertEqual(self.route(title="T", doi="not a doi"), ("title", "T"))
        self.assertEqual(self.route(title="T", key="DBLP:conf/x y"), ("title", "T"))


class ArxivTests(unittest.TestCase):
    def test_a_matching_preprint_is_verified(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        line = v.verify(entry("devlin2018", "misc", author=BERT_AUTHORS, title=BERT_TITLE, year="2018",
                              eprint="1810.04805", archiveprefix="arXiv"))
        self.assertEqual(line["verdict"], "verified", line["reason"])
        self.assertEqual((line["id_type"], line["resolver"], line["ok"], line["title_match"]), ("arxiv", "arxiv", True, 1.0))
        self.assertIn("v2", line["reason"])  # unpinned: names the latest version

    def test_a_wrong_first_author_needs_fixing(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        line = v.verify(entry("x", "misc", author="Smith, John and Chang, Ming-Wei and Lee, Kenton and Toutanova, Kristina",
                              title=BERT_TITLE, year="2018", eprint="1810.04805"))
        self.assertEqual((line["verdict"], line["ok"]), ("needs-fix", False))
        self.assertIn("first author", line["reason"])

    def test_a_missing_author_needs_fixing(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        line = v.verify(entry("x", "misc", author="Devlin, Jacob and Chang, Ming-Wei and Lee, Kenton",
                              title=BERT_TITLE, year="2018", eprint="1810.04805"))
        self.assertEqual((line["verdict"], line["ok"]), ("needs-fix", True))
        self.assertIn("3 of the record's 4 authors", line["reason"])

    def test_an_explicitly_truncated_list_is_not_missing_authors(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        line = v.verify(entry("x", "misc", author="Devlin, Jacob and Chang, Ming-Wei and others",
                              title=BERT_TITLE, year="2018", eprint="1810.04805"))
        self.assertEqual(line["verdict"], "verified", line["reason"])

    def test_an_extra_or_reordered_author_needs_fixing(self) -> None:
        for authors in (BERT_AUTHORS + " and Smith, John",
                        "Devlin, Jacob and Lee, Kenton and Chang, Ming-Wei and Toutanova, Kristina"):
            with self.subTest(authors=authors):
                v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
                line = v.verify(entry("x", "misc", author=authors, title=BERT_TITLE, year="2018", eprint="1810.04805"))
                self.assertEqual(line["verdict"], "needs-fix")

    def test_core_title_words_that_differ_need_fixing(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        line = v.verify(entry("x", "misc", author=BERT_AUTHORS, title="BERT: Language Models are Few-Shot Learners",
                              year="2018", eprint="1810.04805"))
        self.assertEqual((line["verdict"], line["ok"]), ("needs-fix", False))
        self.assertLess(line["title_match"], 0.9)

    def test_a_year_from_neither_version_date_is_a_check(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        line = v.verify(entry("x", "misc", author=BERT_AUTHORS, title=BERT_TITLE, year="2021", eprint="1810.04805"))
        self.assertEqual(line["verdict"], "check")
        self.assertIn("year", line["reason"])

    def test_a_pinned_version_is_checked_and_the_latest_version_read(self) -> None:
        v, http, clock = verifier([
            ("https://export.arxiv.org/", [reply(200, fixture("arxiv_1706.03762v1.xml")),
                                           reply(200, fixture("arxiv_1706.03762.xml"))]),
        ])
        line = v.verify(entry("vaswani2017", "misc", author=ATTENTION_AUTHORS, title="Attention Is All You Need",
                              year="2017", eprint="1706.03762v1", archiveprefix="arXiv"))
        self.assertEqual(line["verdict"], "verified", line["reason"])
        self.assertEqual([c["params"]["id_list"] for c in http.calls], ["1706.03762v1", "1706.03762"])
        self.assertGreaterEqual(sum(clock.slept), 3.0, "arXiv allows one request per three seconds")

    def test_a_version_that_does_not_exist_needs_fixing(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_1706.03762v99.xml")))])
        line = v.verify(entry("x", "misc", author=ATTENTION_AUTHORS, title="Attention Is All You Need",
                              year="2017", eprint="1706.03762v99"))
        self.assertEqual((line["verdict"], line["ok"], line["title_match"]), ("needs-fix", False, None))
        self.assertIn("1706.03762v99", line["reason"])

    def test_a_withdrawn_paper_is_flagged(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_0907.0453.xml")))])
        line = v.verify(entry("k", "misc", author="Kontorovich, Leonid Aryeh", title="Random DFAs are Efficiently PAC Learnable",
                              year="2009", eprint="0907.0453"))
        self.assertEqual((line["verdict"], line["ok"]), ("check", True))
        self.assertIn("withdrawn", line["reason"])

    def test_a_preprint_with_a_published_version_is_a_check(self) -> None:
        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_2007.04965.xml")))])
        authors = "White, Colin and Neiswanger, Willie and Nolen, Sam and Savani, Yash"
        preprint = entry("w", "misc", author=authors, title="A Study on Encodings for Neural Architecture Search",
                         year="2020", eprint="2007.04965", archiveprefix="arXiv")
        line = v.verify(preprint)
        self.assertEqual(line["verdict"], "check")
        self.assertIn("Advances in Neural Information Processing Systems 2020", line["reason"])

        v, _, _ = verifier([("https://export.arxiv.org/", reply(200, fixture("arxiv_2007.04965.xml")))])
        venue = entry("w", "inproceedings", author=authors, title="A Study on Encodings for Neural Architecture Search",
                      year="2020", booktitle="Advances in Neural Information Processing Systems", eprint="2007.04965")
        self.assertEqual(v.verify(venue)["verdict"], "verified")

    def test_arxiv_failures_are_inconclusive(self) -> None:
        cases = {
            "error entry": reply(200, fixture("arxiv_error.xml")),
            "throttled": reply(200, fixture("arxiv_rate_limited.txt")),
            "503": reply(503, "Service Unavailable"),
            "timeout": _http.TransportError("timeout"),
        }
        for name, answer in cases.items():
            with self.subTest(case=name):
                v, _, _ = verifier([("https://export.arxiv.org/", answer)])
                line = v.verify(entry("x", "misc", author=BERT_AUTHORS, title=BERT_TITLE, eprint="1810.04805"))
                self.assertEqual((line["verdict"], line["ok"], line["title_match"]), ("inconclusive", False, None))


class DoiTests(unittest.TestCase):
    BERT_VENUE = dict(author=BERT_AUTHORS, title=BERT_TITLE, year="2019", pages="4171--4186",
                      booktitle="Proceedings of NAACL-HLT", doi="10.18653/v1/N19-1423")

    def crossref(self):
        return ("https://api.crossref.org/works/", reply(200, fixture("crossref_10.18653_v1_N19-1423.json")))

    def test_a_matching_crossref_record_is_verified(self) -> None:
        v, _, _ = verifier([self.crossref()])
        line = v.verify(entry("devlin2019", "inproceedings", **self.BERT_VENUE))
        self.assertEqual((line["verdict"], line["resolver"], line["ok"], line["title_match"]),
                         ("verified", "crossref", True, 1.0), line["reason"])

    def test_a_doi_that_resolves_to_another_paper_needs_fixing(self) -> None:
        v, _, _ = verifier([self.crossref()])
        line = v.verify(entry("x", "inproceedings", author=ATTENTION_AUTHORS, title="Attention Is All You Need",
                              year="2019", doi="10.18653/v1/N19-1423"))
        self.assertEqual((line["verdict"], line["ok"]), ("needs-fix", False))
        self.assertIn("different work", line["reason"])

    def test_page_differences(self) -> None:
        for pages, verdict in (("4171--4190", "check"), ("4100--4186", "needs-fix")):
            with self.subTest(pages=pages):
                v, _, _ = verifier([self.crossref()])
                fields = dict(self.BERT_VENUE, pages=pages)
                self.assertEqual(v.verify(entry("x", "inproceedings", **fields))["verdict"], verdict)

    def test_an_arxiv_doi_is_read_from_datacite(self) -> None:
        v, http, _ = verifier([
            ("https://api.crossref.org/", reply(404, fixture("crossref_404.txt"))),
            ("https://api.datacite.org/", reply(200, fixture("datacite_10.48550_arxiv.1706.03762.json"))),
        ])
        line = v.verify(entry("v", "misc", author=ATTENTION_AUTHORS, title="Attention Is All You Need", year="2017",
                              doi="10.48550/arXiv.1706.03762"))
        self.assertEqual((line["verdict"], line["resolver"]), ("verified", "datacite"), line["reason"])
        self.assertTrue(any("api.datacite.org" in c["url"] for c in http.calls))

    def test_a_doi_registered_nowhere_needs_fixing(self) -> None:
        v, http, _ = verifier([
            ("https://api.crossref.org/", reply(404, fixture("crossref_404.txt"))),
            ("https://api.datacite.org/", reply(404, fixture("datacite_404.json"))),
            ("https://doi.org/", reply(404, "<html>DOI Not Found</html>")),
        ])
        line = v.verify(entry("x", "article", author="Smith, John", title="T", year="2020", doi="10.1234/not-registered"))
        self.assertEqual((line["verdict"], line["resolver"], line["ok"]), ("needs-fix", "doi.org", False))
        self.assertFalse(http.calls[-1]["allow_redirects"])

    def test_a_doi_registered_elsewhere_is_a_check(self) -> None:
        v, _, _ = verifier([
            ("https://api.crossref.org/", reply(404)),
            ("https://api.datacite.org/", reply(404)),
            ("https://doi.org/", reply(302, "", {"Location": "https://publisher.example/x"})),
        ])
        line = v.verify(entry("x", "article", author="Smith, John", title="T", year="2020", doi="10.1234/elsewhere"))
        self.assertEqual((line["verdict"], line["ok"], line["title_match"]), ("check", False, None))

    def test_throttling_and_timeouts_are_inconclusive(self) -> None:
        for answer in (reply(429, "Too Many Requests"), reply(500), _http.TransportError("timeout")):
            with self.subTest(answer=getattr(answer, "status_code", answer)):
                v, _, _ = verifier([("https://api.crossref.org/", answer)])
                line = v.verify(entry("x", "inproceedings", **self.BERT_VENUE))
                self.assertEqual((line["verdict"], line["ok"]), ("inconclusive", False))


class AclDblpTests(unittest.TestCase):
    def test_an_acl_anthology_entry_is_verified_against_its_bib(self) -> None:
        v, http, _ = verifier([("https://aclanthology.org/", reply(200, fixture("acl_N19-1423.bib")))])
        line = v.verify(entry("d", "inproceedings", author=BERT_AUTHORS, title=BERT_TITLE, year="2019",
                              pages="4171--4186", url="https://aclanthology.org/N19-1423/"))
        self.assertEqual((line["verdict"], line["resolver"]), ("verified", "acl"), line["reason"])
        self.assertEqual(http.calls[0]["url"], "https://aclanthology.org/N19-1423.bib")

    def test_an_unknown_acl_id_needs_fixing(self) -> None:
        v, _, _ = verifier([("https://aclanthology.org/", reply(404, ""))])
        line = v.verify(entry("d", "inproceedings", author=BERT_AUTHORS, title=BERT_TITLE, year="2019",
                              url="https://aclanthology.org/N19-9999/"))
        self.assertEqual((line["verdict"], line["resolver"]), ("needs-fix", "acl"))

    def test_a_dblp_record_is_verified_through_sparql(self) -> None:
        v, http, _ = verifier([("https://sparql.dblp.org/", reply(200, fixture("dblp_conf_nips_VaswaniSPUJGKP17.json")))])
        line = v.verify(entry("DBLP:conf/nips/VaswaniSPUJGKP17", "inproceedings", author=ATTENTION_AUTHORS,
                              title="Attention is All you Need", booktitle="NIPS", year="2017", pages="5998--6008"))
        self.assertEqual((line["verdict"], line["resolver"], line["title_match"]), ("verified", "dblp", 1.0), line["reason"])
        self.assertIn("conf/nips/VaswaniSPUJGKP17", http.calls[0]["params"]["query"])
        self.assertEqual(http.calls[0]["headers"]["Accept"], "application/sparql-results+json")

    def test_a_dblp_key_with_no_record_needs_fixing(self) -> None:
        v, _, _ = verifier([("https://sparql.dblp.org/", reply(200, fixture("dblp_empty.json")))])
        line = v.verify(entry("DBLP:conf/nips/NoSuchRecord99", "inproceedings", author="Smith, John", title="T", year="2017"))
        self.assertEqual((line["verdict"], line["resolver"]), ("needs-fix", "dblp"))


class TitleSearchTests(unittest.TestCase):
    BERT = dict(author=BERT_AUTHORS, title=BERT_TITLE, year="2019")

    def test_semantic_scholar_match_verifies(self) -> None:
        v, http, _ = verifier([("https://api.semanticscholar.org/", reply(200, fixture("s2_match_bert.json")))],
                              env={"S2_API_KEY": "S2-SECRET"})
        line = v.verify(entry("d", "inproceedings", **self.BERT))
        self.assertEqual((line["id_type"], line["resolver"], line["verdict"]), ("title", "s2", "verified"), line["reason"])
        self.assertEqual(http.calls[0]["headers"].get("x-api-key"), "S2-SECRET")
        self.assertNotIn("S2-SECRET", json.dumps(line))

    def test_no_key_means_no_key_header(self) -> None:
        v, http, _ = verifier([("https://api.semanticscholar.org/", reply(200, fixture("s2_match_bert.json")))])
        v.verify(entry("d", "inproceedings", **self.BERT))
        self.assertNotIn("x-api-key", http.calls[0]["headers"])

    def test_openalex_is_asked_when_semantic_scholar_is_throttled(self) -> None:
        v, http, _ = verifier([
            ("https://api.semanticscholar.org/", reply(429, fixture("s2_429.json"))),
            ("https://api.openalex.org/", reply(200, fixture("openalex_search_attention.json"))),
        ], env={"OPENALEX_API_KEY": "OA-SECRET"})
        line = v.verify(entry("v", "inproceedings", author=ATTENTION_AUTHORS, title="Attention Is All You Need", year="2017"))
        self.assertEqual((line["resolver"], line["verdict"]), ("openalex", "verified"), line["reason"])
        self.assertEqual(http.calls[1]["params"].get("api_key"), "OA-SECRET")
        self.assertNotIn("OA-SECRET", json.dumps(line))

    def test_no_matching_record_is_unverifiable(self) -> None:
        v, _, _ = verifier([
            ("https://api.semanticscholar.org/", reply(404, '{"error":"Title match not found"}')),
            ("https://api.openalex.org/", reply(200, fixture("openalex_search_attention.json"))),
        ])
        line = v.verify(entry("x", "inproceedings", author="Nobody, Some", title="A Paper That Does Not Exist Anywhere", year="2024"))
        self.assertEqual((line["verdict"], line["ok"]), ("unverifiable", False))

    def test_a_search_that_could_not_ask_is_inconclusive(self) -> None:
        v, _, _ = verifier([
            ("https://api.semanticscholar.org/", reply(429, fixture("s2_429.json"))),
            ("https://api.openalex.org/", _http.TransportError("timeout")),
        ])
        line = v.verify(entry("x", "inproceedings", **self.BERT))
        self.assertEqual((line["verdict"], line["ok"], line["title_match"]), ("inconclusive", False, None))

    def test_one_service_down_and_no_match_elsewhere_is_still_inconclusive(self) -> None:
        v, _, _ = verifier([
            ("https://api.semanticscholar.org/", _http.TransportError("timeout")),
            ("https://api.openalex.org/", reply(200, fixture("openalex_search_attention.json"))),
        ])
        line = v.verify(entry("x", "inproceedings", author="Nobody, Some", title="A Paper That Does Not Exist", year="2024"))
        self.assertEqual(line["verdict"], "inconclusive")

    def test_an_entry_with_nothing_to_look_up_is_unverifiable(self) -> None:
        v, http, _ = verifier([])
        line = v.verify(entry("x", "misc", year="2024"))
        self.assertEqual(line["verdict"], "unverifiable")
        self.assertEqual(http.calls, [])


class FakeNote:
    def __init__(self, **content):
        self.content = {name: {"value": value} for name, value in content.items()}


class FakeOpenReview:
    def __init__(self, note=None, error=None):
        self.note, self.error, self.asked = note, error, []

    def get_note(self, note_id):
        self.asked.append(note_id)
        if self.error:
            raise self.error
        return self.note


class OpenReviewTests(unittest.TestCase):
    CREDS = {"OPENREVIEW_USERNAME": "retrieval@example.invalid", "OPENREVIEW_PASSWORD": "pw-SECRET"}
    VIT = dict(author="Dosovitskiy, Alexey and Beyer, Lucas", url="https://openreview.net/forum?id=YicbFdNTTy",
               title="An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale", year="2021")

    def note(self, venueid="ICLR.cc/2021/Conference", venue="ICLR 2021 Oral"):
        return FakeNote(title=self.VIT["title"], authors=["Alexey Dosovitskiy", "Lucas Beyer"], venueid=venueid, venue=venue)

    def test_without_credentials_openreview_is_not_reached(self) -> None:
        v, http, _ = verifier([])
        line = v.verify(entry("vit", "inproceedings", **self.VIT))
        self.assertEqual((line["verdict"], line["resolver"], line["ok"]), ("unverifiable", "openreview", False))
        self.assertIn("OpenReview not reached", line["reason"])
        self.assertEqual(http.calls, [])

    def test_with_credentials_the_note_is_compared(self) -> None:
        client = FakeOpenReview(self.note())
        v, _, _ = verifier([], env=self.CREDS, openreview_client=lambda env: client)
        line = v.verify(entry("vit", "inproceedings", **self.VIT))
        self.assertEqual((line["verdict"], line["resolver"]), ("verified", "openreview"), line["reason"])
        self.assertEqual(client.asked, ["YicbFdNTTy"])
        self.assertNotIn("pw-SECRET", json.dumps(line))

    def test_withdrawn_and_desk_rejected_submissions_are_flagged(self) -> None:
        for venueid, word in (("ICLR.cc/2024/Conference/Withdrawn_Submission", "withdrawn"),
                              ("ICLR.cc/2024/Conference/Desk_Rejected_Submission", "desk-rejected")):
            with self.subTest(venueid=venueid):
                client = FakeOpenReview(self.note(venueid=venueid, venue="Submitted to ICLR 2024"))
                v, _, _ = verifier([], env=self.CREDS, openreview_client=lambda env, c=client: c)
                line = v.verify(entry("vit", "inproceedings", **self.VIT))
                self.assertEqual(line["verdict"], "check")
                self.assertIn(word, line["reason"])

    def test_a_missing_library_means_not_reached(self) -> None:
        def factory(env):
            raise ImportError("No module named 'openreview'")

        v, _, _ = verifier([], env=self.CREDS, openreview_client=factory)
        line = v.verify(entry("vit", "inproceedings", **self.VIT))
        self.assertEqual(line["verdict"], "unverifiable")
        self.assertIn("openreview-py", line["reason"])

    def test_an_openreview_timeout_is_inconclusive(self) -> None:
        class ReadTimeout(Exception):
            pass

        client = FakeOpenReview(error=ReadTimeout("read timed out"))
        v, _, _ = verifier([], env=self.CREDS, openreview_client=lambda env: client)
        self.assertEqual(v.verify(entry("vit", "inproceedings", **self.VIT))["verdict"], "inconclusive")


class OutputTests(unittest.TestCase):
    def run_cli(self, bib_text, routes, env=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(bib_text, encoding="utf-8")
            http = FakeHttp(routes)
            out, err = io.StringIO(), io.StringIO()
            with patch.object(ve._http, "get", http), patch.object(ve.time, "sleep"), \
                    patch.dict("os.environ", env or {}, clear=False), redirect_stdout(out), redirect_stderr(err):
                code = ve.main([str(path), "--timeout", "5"])
        return code, [json.loads(line) for line in out.getvalue().splitlines() if line.strip()], err.getvalue(), http

    BIB = (
        "@misc{devlin2018,\n  author = {" + BERT_AUTHORS + "},\n  title = {" + BERT_TITLE + "},\n"
        "  year = {2018},\n  eprint = {1810.04805},\n  archiveprefix = {arXiv}\n}\n"
    )

    def test_one_json_line_per_entry_with_exactly_the_contract_keys(self) -> None:
        code, lines, _, http = self.run_cli(self.BIB, [("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 1)
        self.assertEqual(list(lines[0]), KEYS)
        self.assertIn(lines[0]["verdict"], ve.VERDICTS)
        self.assertEqual(http.calls[0]["timeout"], 5.0)

    def test_exit_codes_summarise_the_verdicts(self) -> None:
        wrong = self.BIB.replace("Devlin, Jacob", "Smith, John")
        code, lines, _, _ = self.run_cli(wrong, [("https://export.arxiv.org/", reply(200, fixture("arxiv_1810.04805.xml")))])
        self.assertEqual((code, lines[0]["verdict"]), (1, "needs-fix"))
        code, lines, _, _ = self.run_cli(self.BIB, [("https://export.arxiv.org/", _http.TransportError("timeout"))])
        self.assertEqual((code, lines[0]["verdict"]), (3, "inconclusive"))

    def test_an_empty_or_missing_file_exits_2(self) -> None:
        code, lines, err, _ = self.run_cli("% nothing here\n", [])
        self.assertEqual((code, lines), (2, []))
        self.assertIn("no entries", err)

    def test_record_text_in_a_reason_is_flattened_and_bounded(self) -> None:
        v, _, _ = verifier([("https://api.crossref.org/", reply(200, fixture("crossref_10.18653_v1_N19-1423.json")))])
        line = v.verify(entry("x", "inproceedings", author="Smith, John", title="Something else entirely\nwith a newline",
                              year="2019", doi="10.18653/v1/N19-1423"))
        self.assertNotIn("\n", line["reason"])
        self.assertLess(len(line["reason"]), 600)

    def test_credentials_never_reach_stdout_or_stderr(self) -> None:
        routes = [("https://api.semanticscholar.org/", reply(200, fixture("s2_match_bert.json")))]
        bib = "@inproceedings{d,\n  author = {" + BERT_AUTHORS + "},\n  title = {" + BERT_TITLE + "},\n  year = {2019}\n}\n"
        code, lines, err, _ = self.run_cli(bib, routes, env={"S2_API_KEY": "S2-SECRET", "OPENALEX_API_KEY": "OA-SECRET"})
        self.assertEqual(code, 0)
        self.assertNotIn("SECRET", json.dumps(lines) + err)


if __name__ == "__main__":
    unittest.main()
