"""Offline tests for the bibtex-manager BibTeX tooling.

The parsing, rendering and validation layers are pure text processing, and they
are where citation errors are introduced: a page range silently rewritten, a
title truncated at a nested brace, a DOI left with its URL prefix, two distinct
papers merged because they share a key. The network layer is tested through a
stubbed `_http.get`; nothing here opens a socket.

Adapted from K-Dense-AI/scientific-agent-skills tests/citation-management/
test_scripts.py (MIT, (c) 2025 K-Dense Inc.) at commit 4c84072. Dropped with
the code they tested: the search-script, venue-count and biomedical-identifier
cases. Added here: the stdlib HTTP layer, the DOI registration chain with
recorded fixtures, the removed flags, and a check that every command the docs
show is accepted by the script it names. Run with
`python -m unittest discover -s scripts/tests -p "check_*.py"` from the skill directory.
"""

from __future__ import annotations

import io
import json
import re
import shlex
import socket
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

SKILL_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL_ROOT / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import _common  # noqa: E402
import _http  # noqa: E402
import doi_to_bibtex  # noqa: E402
import extract_metadata  # noqa: E402
import format_bibtex  # noqa: E402
import validate_citations  # noqa: E402


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def reply(status: int, body: bytes | str = b"", headers: dict | None = None, url: str = "") -> _http.Response:
    if isinstance(body, str):
        body = body.encode("utf-8")
    return _http.Response(status, headers or {}, body, url)


BIBLIOGRAPHY = """\
@article{jumper2021,
  author = {Jumper, John and Evans, Richard},
  title = {Highly accurate protein structure prediction},
  journal = {Nature},
  year = {2021},
  volume = {596},
  pages = {583-589},
  doi = {https://doi.org/10.1038/s41586-021-03819-2}
}

@inproceedings{vaswani2017,
  author = {Vaswani, Ashish; Shazeer, Noam},
  title = {Attention Is All You Need},
  booktitle = {NeurIPS},
  year = {2017},
  pages = {pp. 5998--6008}
}
"""


class BibTeXTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.formatter = format_bibtex.BibTeXFormatter()

    def bib(self, text: str = BIBLIOGRAPHY) -> str:
        path = self.root / "refs.bib"
        path.write_text(text, encoding="utf-8")
        return str(path)


class ParsingTests(BibTeXTestCase):
    def test_entries_are_parsed_with_type_key_and_fields(self) -> None:
        entries = self.formatter.parse_bibtex_file(self.bib())
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["key"], "jumper2021")
        self.assertEqual(entries[0]["type"], "article")
        self.assertEqual(entries[0]["fields"]["journal"], "Nature")
        self.assertEqual(entries[1]["type"], "inproceedings")

    def test_an_empty_file_parses_to_no_entries(self) -> None:
        self.assertEqual(self.formatter.parse_bibtex_file(self.bib("")), [])

    def test_comments_outside_entries_are_ignored(self) -> None:
        entries = self.formatter.parse_bibtex_file(
            self.bib("% lead\n@article{a,\n  title = {T},\n  year = {2020}\n}\n% trail\n")
        )
        self.assertEqual([e["key"] for e in entries], ["a"])

    def test_an_entry_closed_on_the_same_line_is_recognised(self) -> None:
        entries = self.formatter.parse_bibtex_file(self.bib("@article{a, title = {T}, year = {2020}}\n"))
        self.assertEqual(entries[0]["fields"]["title"], "T")

    def test_a_nested_brace_in_a_title_survives_parsing(self) -> None:
        entries = self.formatter.parse_bibtex_file(
            self.bib("@article{a,\n  title = {Prediction with {AlphaFold} and {DNA} data},\n  year = {2021}\n}\n")
        )
        self.assertEqual(entries[0]["fields"]["title"], "Prediction with {AlphaFold} and {DNA} data")

    def test_a_comma_inside_a_field_does_not_split_the_field(self) -> None:
        entries = self.formatter.parse_bibtex_file(
            self.bib("@article{a,\n  title = {One, two, three},\n  year = {2021}\n}\n")
        )
        self.assertEqual(entries[0]["fields"]["title"], "One, two, three")
        self.assertEqual(entries[0]["fields"]["year"], "2021")

    def test_string_and_comment_blocks_are_not_treated_as_entries(self) -> None:
        entries = self.formatter.parse_bibtex_file(
            self.bib('@string{nat = "Nature"}\n@comment{x}\n@article{a,\n  title = {T},\n  year = {2021}\n}\n')
        )
        self.assertEqual([e["key"] for e in entries], ["a"])

    def test_quoted_field_values_are_read_as_well_as_braced_ones(self) -> None:
        entries = self.formatter.parse_bibtex_file(
            self.bib('@article{a,\n  title = "Quoted Title",\n  year = {2020}\n}\n')
        )
        self.assertEqual(entries[0]["fields"]["title"], "Quoted Title")

    def test_an_unreadable_file_returns_no_entries_rather_than_raising(self) -> None:
        self.assertEqual(self.formatter.parse_bibtex_file(str(self.root / "absent.bib")), [])

    def test_an_acl_anthology_export_parses(self) -> None:
        entries = _common.parse_bibtex(fixture_bytes("acl_N19-1423.bib").decode("utf-8"))
        self.assertEqual(entries[0]["key"], "devlin-etal-2019-bert")
        self.assertIn("Toutanova, Kristina", entries[0]["fields"]["author"])
        self.assertEqual(entries[0]["fields"]["pages"], "4171--4186")


class FixTests(BibTeXTestCase):
    def _fixed_fields(self, **fields) -> dict:
        entry = {"key": "k", "type": "article", "fields": fields}
        return self.formatter.fix_common_issues(entry)["fields"]

    def test_a_single_hyphen_page_range_becomes_an_en_dash_range(self) -> None:
        self.assertEqual(self._fixed_fields(pages="583-589")["pages"], "583--589")

    def test_an_already_correct_range_is_left_alone(self) -> None:
        self.assertEqual(self._fixed_fields(pages="583--589")["pages"], "583--589")

    def test_a_pp_prefix_is_stripped(self) -> None:
        for raw in ("pp. 5998--6008", "PP.5998--6008"):
            with self.subTest(raw=raw):
                self.assertEqual(self._fixed_fields(pages=raw)["pages"], "5998--6008")

    def test_a_doi_loses_its_url_prefix(self) -> None:
        for raw in ("https://doi.org/10.1038/x", "http://doi.org/10.1038/x", "doi:10.1038/x"):
            with self.subTest(raw=raw):
                self.assertEqual(self._fixed_fields(doi=raw)["doi"], "10.1038/x")

    def test_author_separators_are_normalised_to_and(self) -> None:
        self.assertEqual(
            self._fixed_fields(author="Vaswani, A.; Shazeer, N.")["author"], "Vaswani, A. and Shazeer, N."
        )
        self.assertEqual(self._fixed_fields(author="Smith, J. & Jones, K.")["author"], "Smith, J. and Jones, K.")

    def test_fixing_does_not_mutate_the_original_entry(self) -> None:
        entry = {"key": "k", "type": "article", "fields": {"pages": "1-2"}}
        self.formatter.fix_common_issues(entry)
        self.assertEqual(entry["fields"]["pages"], "1-2")

    def test_absent_fields_are_not_invented(self) -> None:
        self.assertEqual(self._fixed_fields(title="T"), {"title": "T"})


class DeduplicationTests(BibTeXTestCase):
    def _entries(self, *specs) -> list:
        return [{"key": key, "type": "article", "fields": fields} for key, fields in specs]

    def test_entries_sharing_a_doi_collapse_to_one(self) -> None:
        entries = self._entries(("a2021", {"doi": "10.1/x"}), ("b2021", {"doi": "10.1/x"}))
        self.assertEqual(len(self.formatter.deduplicate_entries(entries)), 1)

    def test_entries_sharing_a_citation_key_collapse_to_one(self) -> None:
        entries = self._entries(("same", {"doi": "10.1/a"}), ("same", {"doi": "10.1/b"}))
        self.assertEqual(len(self.formatter.deduplicate_entries(entries)), 1)

    def test_distinct_entries_all_survive(self) -> None:
        entries = self._entries(("a", {"doi": "10.1/a"}), ("b", {"doi": "10.1/b"}), ("c", {}))
        self.assertEqual(len(self.formatter.deduplicate_entries(entries)), 3)

    def test_the_first_occurrence_is_kept(self) -> None:
        entries = self._entries(("first", {"doi": "10.1/x"}), ("second", {"doi": "10.1/x"}))
        self.assertEqual(self.formatter.deduplicate_entries(entries)[0]["key"], "first")


class SortTests(BibTeXTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.entries = [
            {"key": "zeta", "type": "article", "fields": {"year": "2019", "author": "Young, A.", "title": "Beta"}},
            {"key": "alpha", "type": "article", "fields": {"year": "2021", "author": "Adams, B.", "title": "Alpha"}},
        ]

    def test_the_default_sort_is_by_citation_key(self) -> None:
        self.assertEqual([e["key"] for e in self.formatter.sort_entries(self.entries)], ["alpha", "zeta"])

    def test_descending_reverses_the_order(self) -> None:
        ordered = self.formatter.sort_entries(self.entries, "year", True)
        self.assertEqual([e["key"] for e in ordered], ["alpha", "zeta"])

    def test_entries_missing_the_sort_field_go_last(self) -> None:
        ordered = self.formatter.sort_entries(self.entries + [{"key": "omega", "type": "misc", "fields": {}}], "year")
        self.assertEqual(ordered[-1]["key"], "omega")


class RenderTests(BibTeXTestCase):
    def test_a_formatted_entry_reparses_to_the_same_fields(self) -> None:
        original = self.formatter.parse_bibtex_file(self.bib())[0]
        path = self.root / "round-trip.bib"
        path.write_text(self.formatter.format_entry(original), encoding="utf-8")
        reparsed = self.formatter.parse_bibtex_file(str(path))[0]
        self.assertEqual(reparsed["fields"], original["fields"])

    def test_a_protected_title_round_trips_without_losing_a_brace(self) -> None:
        source = "@article{a,\n  title = {Prediction with {AlphaFold}},\n  author = {Jumper, John},\n  year = {2021}\n}\n"
        rendered = self.formatter.format_entry(self.formatter.parse_bibtex_file(self.bib(source))[0])
        self.assertEqual(rendered.count("{"), rendered.count("}"))
        self.assertIn("{Prediction with {AlphaFold}}", rendered)

    def test_formatting_is_idempotent(self) -> None:
        first = self.formatter.format_file(self.bib(), output=None)
        path = self.root / "once.bib"
        path.write_text(first, encoding="utf-8")
        self.assertEqual(first, self.formatter.format_file(str(path), output=None))

    def test_formatting_a_file_applies_every_fix(self) -> None:
        output = self.root / "clean.bib"
        self.formatter.format_file(self.bib(), output=str(output))
        text = output.read_text(encoding="utf-8")
        self.assertIn("583--589", text)
        self.assertNotIn("https://doi.org/", text)
        self.assertNotIn("pp. ", text)
        self.assertIn("Vaswani, Ashish and Shazeer, Noam", text)


class ValidationTests(BibTeXTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.validator = validate_citations.CitationValidator()

    def test_a_complete_article_raises_no_errors(self) -> None:
        entry = {"key": "k", "type": "article",
                 "fields": {"author": "Jumper, John", "title": "T", "journal": "Nature", "year": "2021"}}
        errors, _ = self.validator.validate_entry(entry)
        self.assertEqual(errors, [])

    def test_a_missing_required_field_is_reported(self) -> None:
        errors, _ = self.validator.validate_entry({"key": "k", "type": "article", "fields": {"title": "T", "year": "2021"}})
        self.assertIn("author", " ".join(str(error) for error in errors).lower())

    def test_duplicate_detection_finds_repeated_entries(self) -> None:
        entries = self.formatter.parse_bibtex_file(self.bib(BIBLIOGRAPHY + BIBLIOGRAPHY))
        self.assertTrue(self.validator.detect_duplicates(entries))

    def test_manuscript_citation_keys_are_extracted(self) -> None:
        manuscript = self.root / "paper.tex"
        manuscript.write_text("As shown \\cite{jumper2021} and \\citep{vaswani2017,smith2020}.\n", encoding="utf-8")
        keys = self.validator.parse_manuscript_citations(str(manuscript))
        self.assertEqual(sorted(keys), ["jumper2021", "smith2020", "vaswani2017"])

    def test_the_valid_entry_count_never_goes_negative(self) -> None:
        report = self.validator.validate_file(self.bib("@article{a,\n  title = {T}\n}\n"))
        self.assertEqual(report["valid_entries"], 0)
        self.assertGreater(len(report["errors"]), 1)

    def test_the_reference_count_targets_are_gone(self) -> None:
        """A reference-count floor rewards padding the bibliography."""
        self.assertFalse(hasattr(validate_citations, "VENUE_STANDARDS"))
        report = self.validator.validate_file(self.bib())
        self.assertNotIn("venue_standard_checked", report)
        self.assertNotIn("min_count_checked", report)


class HttpTests(unittest.TestCase):
    """The one network layer: statuses come back, transport failures raise."""

    def test_an_http_error_status_is_returned_not_raised(self) -> None:
        error = urllib.error.HTTPError("https://x.test/a?api_key=S", 404, "Not Found", {}, io.BytesIO(b"nope"))
        with patch.object(_http, "_open", side_effect=error):
            response = _http.get("https://x.test/a")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.text, "nope")

    def test_a_timeout_raises_transport_error_without_the_url(self) -> None:
        with patch.object(_http, "_open", side_effect=socket.timeout("timed out")):
            with self.assertRaises(_http.TransportError) as caught:
                _http.get("https://x.test/a?api_key=SECRET")
        self.assertNotIn("SECRET", str(caught.exception))
        self.assertNotIn("x.test", str(caught.exception))

    def test_an_unreachable_host_raises_transport_error(self) -> None:
        with patch.object(_http, "_open", side_effect=urllib.error.URLError("no route")):
            with self.assertRaises(_http.TransportError):
                _http.get("https://x.test/")

    def test_headers_are_read_case_insensitively(self) -> None:
        response = reply(302, b"", {"Location": "https://example.org/x"})
        self.assertEqual(response.header("location"), "https://example.org/x")
        self.assertIsNone(response.header("Retry-After"))

    def test_params_are_encoded_into_the_url(self) -> None:
        seen = {}

        def fake_open(request, timeout, allow_redirects):
            seen["url"] = request.full_url
            return reply(200, b"{}")

        with patch.object(_http, "_open", side_effect=fake_open):
            _http.get("https://x.test/q", params={"query": "a b&c"})
        self.assertEqual(seen["url"], "https://x.test/q?query=a+b%26c")


class DoiRegistrationTests(unittest.TestCase):
    """Crossref, then DataCite, then the resolver; only a 404 at all three is 'not registered'."""

    def setUp(self) -> None:
        self.validator = validate_citations.CitationValidator()
        self.sleep = patch.object(validate_citations.time, "sleep")
        self.sleep.start()
        self.addCleanup(self.sleep.stop)

    def check(self, *responses, doi="10.18653/v1/N19-1423"):
        with patch.object(validate_citations._http, "get", side_effect=list(responses)) as get:
            result = self.validator.verify_doi(doi)
        return result, get

    def test_a_crossref_record_confirms_registration(self) -> None:
        (ok, metadata), _ = self.check(reply(200, fixture_bytes("crossref_10.18653_v1_N19-1423.json")))
        self.assertTrue(ok)
        self.assertIn("Devlin", metadata["authors"])

    def test_an_arxiv_doi_is_found_at_datacite_after_a_crossref_404(self) -> None:
        (ok, _), get = self.check(
            reply(404, fixture_bytes("crossref_404.txt")),
            reply(200, fixture_bytes("datacite_10.48550_arxiv.1706.03762.json")),
            doi="10.48550/arXiv.1706.03762",
        )
        self.assertTrue(ok)
        self.assertIn("api.datacite.org", get.call_args_list[1].args[0])

    def test_a_doi_unknown_everywhere_is_not_registered(self) -> None:
        (ok, _), _ = self.check(reply(404, b"Resource not found."), reply(404, fixture_bytes("datacite_404.json")), reply(404, b""))
        self.assertIs(ok, False)

    def test_a_resolver_redirect_means_another_agency_registered_it(self) -> None:
        (ok, _), get = self.check(reply(404), reply(404), reply(302, b"", {"Location": "https://publisher.example/x"}))
        self.assertTrue(ok)
        self.assertFalse(get.call_args_list[2].kwargs.get("allow_redirects", True))

    def test_throttling_and_server_errors_are_inconclusive(self) -> None:
        for status in (429, 500, 503):
            with self.subTest(status=status):
                (ok, _), _ = self.check(reply(status))
                self.assertIsNone(ok)

    def test_a_transport_failure_is_inconclusive_never_a_verdict(self) -> None:
        with patch.object(validate_citations._http, "get", side_effect=_http.TransportError("timeout")):
            self.assertEqual(self.validator.verify_doi("10.1/x"), (None, None))

    def test_a_crossref_record_for_another_doi_is_inconclusive(self) -> None:
        (ok, _), _ = self.check(reply(200, fixture_bytes("crossref_10.18653_v1_N19-1423.json")), doi="10.18653/v1/N19-9999")
        self.assertIsNone(ok)

    def test_inconclusive_lookups_become_doi_unverified_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text("@misc{a,\n  title = {T},\n  year = {2021},\n  doi = {10.1234/x}\n}\n", encoding="utf-8")
            with patch.object(validate_citations._http, "get", side_effect=_http.TransportError("timeout")), \
                    redirect_stderr(io.StringIO()):
                report = self.validator.validate_file(str(path), check_dois=True)
        self.assertEqual([w["type"] for w in report["warnings"]], ["doi_unverified"])
        self.assertFalse(any(e["type"] == "invalid_doi" for e in report["errors"]))


class ValidateCliTests(BibTeXTestCase):
    def run_main(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with patch.object(sys, "argv", ["validate_citations.py", *argv]), redirect_stdout(out), \
                redirect_stderr(io.StringIO()):
            try:
                validate_citations.main()
                code = 0
            except SystemExit as stop:
                code = stop.code or 0
        return code, out.getvalue()

    def test_the_removed_count_flags_are_rejected(self) -> None:
        for flag in (["--venue", "neurips"], ["--min-count", "40"]):
            with self.subTest(flag=flag[0]):
                code, _ = self.run_main(self.bib(), *flag)
                self.assertEqual(code, 2)

    def test_an_unresolved_manuscript_citation_fails_the_run(self) -> None:
        manuscript = self.root / "paper.tex"
        manuscript.write_text("\\cite{vaswani2017,missing2024}\n", encoding="utf-8")
        code, out = self.run_main(self.bib(), "--manuscript", str(manuscript))
        self.assertEqual(code, 1)
        self.assertIn("missing2024", out)

    def test_the_report_is_written_as_json(self) -> None:
        report = self.root / "report.json"
        self.run_main(self.bib(), "--report", str(report))
        self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["total_entries"], 2)


class DoiToBibtexTests(unittest.TestCase):
    def setUp(self) -> None:
        self.converter = doi_to_bibtex.DOIConverter()

    def convert(self, response):
        with patch.object(doi_to_bibtex._http, "get", return_value=response) as get, redirect_stderr(io.StringIO()):
            return self.converter.doi_to_bibtex("https://doi.org/10.18653/v1/N19-1423"), get

    def test_negotiated_bibtex_is_rekeyed_to_the_shared_scheme(self) -> None:
        entry, get = self.convert(reply(200, fixture_bytes("acl_N19-1423.bib")))
        self.assertTrue(entry.startswith("@inproceedings{Devlin2019bert,"))
        self.assertEqual(get.call_args.kwargs["headers"]["Accept"], "application/x-bibtex")
        self.assertTrue(get.call_args.args[0].startswith("https://doi.org/10.18653/v1/N19-1423"))

    def test_a_missing_doi_yields_nothing(self) -> None:
        entry, _ = self.convert(reply(404))
        self.assertIsNone(entry)

    def test_a_non_bibtex_body_is_refused(self) -> None:
        entry, _ = self.convert(reply(200, "<html>a landing page</html>"))
        self.assertIsNone(entry)

    def test_a_dataset_type_becomes_misc(self) -> None:
        entry, _ = self.convert(reply(200, "@data{x, author = {Doe, Jane}, title = {A Dataset}, year = {2024}}"))
        self.assertTrue(entry.startswith("@misc{"))

    def test_a_transport_failure_yields_nothing(self) -> None:
        with patch.object(doi_to_bibtex._http, "get", side_effect=_http.TransportError("timeout")), \
                redirect_stderr(io.StringIO()):
            self.assertIsNone(self.converter.doi_to_bibtex("10.1/x"))


class ExtractMetadataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.extractor = extract_metadata.MetadataExtractor()

    def test_identifier_types(self) -> None:
        cases = {
            "10.18653/v1/N19-1423": "doi",
            "doi:10.18653/v1/N19-1423": "doi",
            "1810.04805": "arxiv",
            "1810.04805v2": "arxiv",
            "arXiv:1810.04805": "arxiv",
            "hep-th/9901001": "arxiv",
            "https://arxiv.org/abs/1810.04805v2": "arxiv",
            "https://doi.org/10.18653/v1/N19-1423": "doi",
            "https://example.org/paper": "url",
        }
        for identifier, kind in cases.items():
            with self.subTest(identifier=identifier):
                self.assertEqual(self.extractor.identify_type(identifier)[0], kind)

    def test_a_bare_number_is_not_guessed_to_be_anything(self) -> None:
        self.assertEqual(self.extractor.identify_type("34265844")[0], "unknown")

    def test_an_arxiv_record_becomes_a_misc_preprint(self) -> None:
        with patch.object(extract_metadata._http, "get", return_value=reply(200, fixture_bytes("arxiv_1810.04805.xml"))):
            metadata = self.extractor.extract_from_arxiv("1810.04805")
        self.assertEqual(metadata["entry_type"], "misc")
        self.assertEqual(metadata["authors"], "Jacob Devlin and Ming-Wei Chang and Kenton Lee and Kristina Toutanova")
        fields = _common.parse_bibtex(self.extractor.metadata_to_bibtex(metadata))[0]["fields"]
        self.assertEqual(fields["howpublished"], "arXiv:1810.04805")
        self.assertEqual(fields["note"], "Preprint")

    def test_an_arxiv_error_entry_yields_nothing(self) -> None:
        with patch.object(extract_metadata._http, "get", return_value=reply(200, fixture_bytes("arxiv_error.xml"))), \
                redirect_stderr(io.StringIO()):
            self.assertIsNone(self.extractor.extract_from_arxiv("1810.04805"))

    def test_a_crossref_record_maps_to_inproceedings(self) -> None:
        with patch.object(extract_metadata._http, "get",
                          return_value=reply(200, fixture_bytes("crossref_10.18653_v1_N19-1423.json"))):
            metadata = self.extractor.extract_from_doi("10.18653/v1/N19-1423")
        self.assertEqual(metadata["entry_type"], "inproceedings")
        fields = _common.parse_bibtex(self.extractor.metadata_to_bibtex(metadata))[0]["fields"]
        self.assertIn("North American Chapter", fields["booktitle"])
        self.assertEqual(fields["pages"], "4171--4186")

    def test_a_page_advertising_its_doi_is_resolved_through_crossref(self) -> None:
        page = '<html><head><meta name="citation_doi" content="10.18653/v1/N19-1423"></head></html>'
        responses = [reply(200, page), reply(200, fixture_bytes("crossref_10.18653_v1_N19-1423.json"))]
        with patch.object(extract_metadata._http, "get", side_effect=responses), redirect_stderr(io.StringIO()):
            metadata = self.extractor.extract_from_url("https://aclanthology.org/N19-1423/")
        self.assertEqual(metadata["doi"], "10.18653/v1/N19-1423")

    def test_a_book_keeps_its_publisher(self) -> None:
        bibtex = self.extractor.metadata_to_bibtex(
            {"entry_type": "book", "authors": "Smith, John", "title": "A Book", "year": "2021", "publisher": "MIT Press"}
        )
        self.assertEqual(_common.parse_bibtex(bibtex)[0]["fields"]["publisher"], "MIT Press")

    def test_only_one_note_field_is_emitted(self) -> None:
        bibtex = self.extractor.metadata_to_bibtex(
            {"type": "arxiv", "entry_type": "misc", "arxiv_id": "2103.1", "authors": "Smith, John", "title": "T", "year": "2021"}
        )
        self.assertEqual(bibtex.count("note "), 1)

    def test_a_published_preprint_gains_its_journal(self) -> None:
        self.assertEqual(self.extractor._journal_from_arxiv_ref("Nature 596, 583-589 (2021)"), "Nature")

    def test_json_input_needs_a_supported_identifier(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ids.json"
            path.write_text(json.dumps({"results": [{"doi": "10.1/x"}, {"arxiv_id": "1810.04805"}]}), encoding="utf-8")
            self.assertEqual(extract_metadata.read_identifiers(str(path)), ["10.1/x", "1810.04805"])
            path.write_text(json.dumps({"results": [{"title": "no identifier"}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                extract_metadata.read_identifiers(str(path))


class PageTests(unittest.TestCase):
    def test_ranges(self) -> None:
        self.assertEqual(_common.format_pages("583-589"), "583--589")
        self.assertEqual(_common.format_pages("583--589"), "583--589")
        self.assertEqual(_common.format_pages("pp. 5998--6008"), "5998--6008")
        self.assertEqual(_common.format_pages("583\u2013589"), "583--589")

    def test_an_abbreviated_end_page_is_expanded(self) -> None:
        # Some indexes abbreviate the end page; `1123--30` is not a range anyone can resolve.
        self.assertEqual(_common.format_pages("1123-30"), "1123--1130")

    def test_an_article_number_is_left_alone(self) -> None:
        for raw in ("e0123456", "12", "1,3,5"):
            with self.subTest(raw=raw):
                self.assertEqual(_common.format_pages(raw), raw)

    def test_an_empty_value_yields_an_empty_string(self) -> None:
        self.assertEqual(_common.format_pages(None), "")


class CitationKeyTests(unittest.TestCase):
    def test_name_orders(self) -> None:
        self.assertEqual(_common.citation_key("Jumper, John", "2021", "Highly accurate prediction"), "Jumper2021highly")
        self.assertEqual(_common.citation_key("Smith JA", "2021", "A study"), "Smith2021study")
        self.assertEqual(_common.citation_key("John Smith", "2021", "A study"), "Smith2021study")

    def test_a_key_is_always_safe_to_use(self) -> None:
        for authors in ("", "$(touch pwned)", "`id`", "van der Berg, Jan", "\u674e, \u660e", "M\u00fcller, Hans"):
            with self.subTest(authors=authors):
                self.assertRegex(_common.citation_key(authors, "2021", "A study"), r"^[A-Za-z0-9]+$")

    def test_the_same_paper_from_two_sources_gets_the_same_key(self) -> None:
        self.assertEqual(
            _common.citation_key("Devlin, Jacob", "2019", "BERT: Pre-training"),
            _common.citation_key("Jacob Devlin", "2019", "BERT: Pre-training"),
        )


class TitleProtectionTests(unittest.TestCase):
    def test_protection_is_idempotent(self) -> None:
        once = _common.protect_title("Training a GPU kernel with AI")
        self.assertEqual(_common.protect_title(once), once)
        self.assertIn("{GPU}", once)


class RekeyTests(BibTeXTestCase):
    def test_a_key_collision_gets_a_suffix(self) -> None:
        entries = [
            {"key": "x", "type": "article", "fields": {"author": "Smith, J", "year": "2021", "title": "A study"}},
            {"key": "y", "type": "article", "fields": {"author": "Smith, J", "year": "2021", "title": "A study"}},
        ]
        keys = [e["key"] for e in self.formatter.rekey_entries(entries)]
        self.assertEqual(keys, ["Smith2021study", "Smith2021studyb"])


class Utf8OutputTests(BibTeXTestCase):
    """Redirected stdout on Windows defaults to the ANSI code page (cp936, cp1252), so
    `script > refs.bib` would write a .bib in a legacy encoding. The CLIs write UTF-8."""

    def legacy_stdout(self):
        return io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")

    def run_cli(self, module, argv, response=None):
        stdout = self.legacy_stdout()
        stub = patch.object(_http, "get", return_value=response) if response is not None else patch.object(_http, "get")
        with patch.object(sys, "argv", argv), patch.object(sys, "stdout", stdout), stub, \
                redirect_stderr(io.StringIO()):
            try:
                module.main()
            except SystemExit:
                pass
            stdout.flush()
            return stdout.buffer.getvalue()

    def test_format_bibtex_writes_utf8(self) -> None:
        path = self.bib("@article{a,\n  author = {Müller, Hans and 李, 明},\n"
                        "  title = {T},\n  journal = {J},\n  year = {2021}\n}\n")
        data = self.run_cli(format_bibtex, ["format_bibtex.py", path])
        self.assertIn("Müller".encode("utf-8"), data)
        self.assertIn("李".encode("utf-8"), data)

    def test_doi_to_bibtex_writes_utf8(self) -> None:
        body = "@inproceedings{x, author = {Kaiser, Łukasz}, title = {T}, year = {2019}, pages = {4171–4186}}"
        data = self.run_cli(doi_to_bibtex, ["doi_to_bibtex.py", "10.18653/v1/N19-1423"], reply(200, body))
        self.assertIn("4171–4186".encode("utf-8"), data)
        self.assertIn("Łukasz".encode("utf-8"), data)


def documented_commands():
    """Every `python scripts/<name>.py ...` command shown in SKILL.md or a reference file."""
    sources = [SKILL_ROOT / "SKILL.md", *sorted((SKILL_ROOT / "references").glob("*.md"))]
    found = []
    for path in sources:
        text = path.read_text(encoding="utf-8").replace("\\\n", " ")
        for line in text.splitlines():
            match = re.search(r"python3? scripts/(\w+)\.py(.*)$", line)
            if not match:
                continue
            rest = match.group(2).split(" #", 1)[0]
            rest = re.split(r"\s(?:\||>>?|&&|;)\s", rest, maxsplit=1)[0]
            rest = rest.rstrip("`").strip()
            found.append((path.name, match.group(1), rest))
    return found


class DocumentedCommandTests(unittest.TestCase):
    """Every flag the documentation shows must be one the script accepts."""

    PARSERS = {
        "doi_to_bibtex": doi_to_bibtex.build_parser,
        "extract_metadata": extract_metadata.build_parser,
        "format_bibtex": format_bibtex.build_parser,
        "validate_citations": validate_citations.build_parser,
    }

    def test_commands_were_found(self) -> None:
        self.assertGreater(len(documented_commands()), 5)

    def test_every_documented_command_parses(self) -> None:
        import verify_entries

        parsers = dict(self.PARSERS, verify_entries=verify_entries.build_parser)
        for source, script, rest in documented_commands():
            with self.subTest(source=source, command=f"{script} {rest}"):
                self.assertIn(script, parsers, f"{source} documents a script that does not exist")
                try:
                    parsers[script]().parse_args(shlex.split(rest))
                except SystemExit as stop:
                    self.fail(f"{source}: `{script}.py {rest}` is rejected (exit {stop.code})")

    def test_every_script_is_documented(self) -> None:
        documented = {script for _, script, _ in documented_commands()}
        for script in sorted(SCRIPTS.glob("*.py")):
            if script.name.startswith("_"):
                continue
            with self.subTest(script=script.name):
                self.assertIn(script.stem, documented)

    def test_every_reference_file_is_linked_from_skill_md(self) -> None:
        skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        for reference in sorted((SKILL_ROOT / "references").glob("*.md")):
            with self.subTest(reference=reference.name):
                self.assertIn(f"references/{reference.name}", skill_md)


if __name__ == "__main__":
    unittest.main()
