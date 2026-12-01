"""Offline tests for the paper-lookup scripts that survived the AI-scope pruning.

No network. Every fixture except one is a trimmed copy of a real response
captured on 2026-07-27. `arxiv_error.xml` is reconstructed from a verified live
response (arXiv throttles repeated malformed requests, so the bytes could not be
saved a second time).

The exit codes are the point of the suite, because each is a failure the
upstream API reports as success:

    arxiv_atom.py -> 3 on arXiv's HTTP-200 error feed, 5 on its plain-text throttle
    paginate.py   -> 4 when a walk ends short of the reported total

Adapted from K-Dense-AI/scientific-agent-skills tests/paper-lookup/test_scripts.py
and its fixtures (MIT, (c) 2025 K-Dense Inc.) at commit 4c84072: the JATS and
biomedical-adapter cases were dropped with the code they tested, and the
upstream `skill_contract` helpers were replaced by the local structure checks
at the end. Run with
`python -m unittest discover -s scripts/tests -p "check_*.py"` from the skill
directory; the check_ prefix keeps pytest in a host project from collecting it.
"""

from __future__ import annotations

import ast
import io
import json
import re
import sys
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

SKILL_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL_ROOT / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import _common  # noqa: E402
import arxiv_atom  # noqa: E402
import openalex_abstract  # noqa: E402
import paginate  # noqa: E402

CLIS = {"arxiv_atom.py": arxiv_atom, "openalex_abstract.py": openalex_abstract, "paginate.py": paginate}


def run_script(name: str, *args: str, env: dict | None = None) -> types.SimpleNamespace:
    """Run a script's main() in-process, as its command line would, capturing exit code and output."""
    stdout, stderr = io.StringIO(), io.StringIO()
    with patch.dict("os.environ", env or {}), redirect_stdout(stdout), redirect_stderr(stderr):
        try:
            code = CLIS[name].main(list(args)) or 0
        except SystemExit as stop:
            code = stop.code if isinstance(stop.code, int) else (0 if stop.code is None else 1)
    return types.SimpleNamespace(returncode=code, stdout=stdout.getvalue(), stderr=stderr.getvalue())


def fixture(name: str) -> str:
    return str(FIXTURES / name)


class CommonTests(unittest.TestCase):
    def test_collapse_ws_flattens_arxiv_hard_wrapping(self) -> None:
        wrapped = "The dominant sequence\n  transduction models\tare based on"
        self.assertEqual(
            _common.collapse_ws(wrapped), "The dominant sequence transduction models are based on"
        )

    def test_collapse_ws_handles_none(self) -> None:
        self.assertEqual(_common.collapse_ws(None), "")

    def test_strip_control_keeps_tab_and_newline(self) -> None:
        self.assertEqual(_common.strip_control("a\x00b\tc\nd\x07"), "ab\tc\nd")

    def test_read_input_rejects_oversized_file(self) -> None:
        with self.assertRaises(_common.InputError):
            _common.read_input(fixture("openalex_work.json"), max_bytes=10)

    def test_read_input_rejects_missing_file(self) -> None:
        with self.assertRaises(_common.InputError):
            _common.read_input(str(FIXTURES / "does-not-exist.json"))

    def test_load_json_attributes_the_parse_failure_to_the_source(self) -> None:
        with self.assertRaises(_common.InputError) as caught:
            _common.load_json(fixture("arxiv_feed.xml"))
        self.assertIn("arxiv_feed.xml", str(caught.exception))

    def test_emit_writes_utf8_even_when_stdout_is_a_legacy_code_page(self) -> None:
        """Redirected stdout on Windows defaults to cp936 or cp1252; author names do not fit."""
        legacy = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
        with patch("sys.stdout", legacy):
            _common.emit({"authors": ["Łukasz Kaiser", "李明"]})
            legacy.flush()
            data = legacy.buffer.getvalue()
        self.assertIn("Łukasz".encode("utf-8"), data)
        self.assertIn("李明".encode("utf-8"), data)


class ReconciliationTests(unittest.TestCase):
    """The three outcomes must stay distinguishable."""

    def test_complete_walk(self) -> None:
        record = _common.Reconciliation(expected=360, retrieved=360, pages=12)
        self.assertTrue(record.complete)
        self.assertTrue(record.ok)
        self.assertNotIn("shortfall", record.as_dict())

    def test_bound_is_explained_not_a_failure(self) -> None:
        record = _common.Reconciliation(
            expected=697030, retrieved=100, pages=2, stopped_at_limit=True
        )
        self.assertFalse(record.complete)
        self.assertTrue(record.ok)
        summary = record.as_dict()
        self.assertEqual(summary["shortfall"], 696930)
        self.assertIn("max-records", summary["shortfall_reason"])

    def test_unexplained_shortfall_is_not_ok(self) -> None:
        record = _common.Reconciliation(expected=360, retrieved=120, pages=4)
        self.assertFalse(record.ok)
        self.assertIn("UNEXPLAINED", record.as_dict()["shortfall_reason"])

    def test_absent_total_is_a_documented_state(self) -> None:
        record = _common.Reconciliation(expected=None, retrieved=5, pages=1)
        self.assertTrue(record.ok)
        self.assertIn("expected_total_note", record.as_dict())


class RedactionTests(unittest.TestCase):
    """Credentials must never reach the provenance output."""

    def test_api_key_value_is_replaced_but_the_parameter_survives(self) -> None:
        redacted = _common.redact_url("https://api.openalex.org/works?cursor=*&api_key=SECRET")
        self.assertNotIn("SECRET", redacted)
        self.assertIn("api_key=REDACTED", redacted)
        self.assertIn("cursor=", redacted)

    def test_contact_details_are_redacted_too(self) -> None:
        for param in ("mailto", "email", "tool"):
            with self.subTest(param=param):
                redacted = _common.redact_url(f"https://api.crossref.org/works?{param}=me@x.com")
                self.assertNotIn("me@x.com", redacted)

    def test_redaction_is_case_insensitive_on_the_parameter_name(self) -> None:
        self.assertNotIn("SECRET", _common.redact_url("https://x.test/?API_KEY=SECRET"))

    def test_urls_without_a_query_are_untouched(self) -> None:
        url = "https://export.arxiv.org/abs/1706.03762"
        self.assertEqual(_common.redact_url(url), url)

    def test_dry_run_output_carries_no_key(self) -> None:
        result = run_script(
            "paginate.py",
            "--api",
            "openalex",
            "--query",
            "search=diffusion policy",
            "--dry-run",
            env={"OPENALEX_API_KEY": "SECRET_TEST_KEY"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("SECRET_TEST_KEY", result.stdout)
        self.assertIn("api_key=REDACTED", result.stdout)


class ArxivTests(unittest.TestCase):
    def test_entry_is_parsed_with_version_split(self) -> None:
        result = run_script("arxiv_atom.py", fixture("arxiv_feed.xml"))
        self.assertEqual(result.returncode, 0, result.stderr)
        entry = json.loads(result.stdout)["entries"][0]
        self.assertEqual(entry["arxiv_id"], "1706.03762")
        self.assertEqual(entry["arxiv_id_versioned"], "1706.03762v7")
        self.assertEqual(entry["version"], "7")

    def test_pdf_link_is_selected_by_rel_not_position(self) -> None:
        """The feed's own <link> precedes the entries and must not be picked up."""
        result = run_script("arxiv_atom.py", fixture("arxiv_feed.xml"))
        entry = json.loads(result.stdout)["entries"][0]
        self.assertEqual(entry["pdf_url"], "https://arxiv.org/pdf/1706.03762v7")
        self.assertEqual(entry["abstract_url"], "https://arxiv.org/abs/1706.03762v7")
        self.assertNotIn("api/query", entry["pdf_url"])

    def test_hard_wrapped_title_and_abstract_are_collapsed(self) -> None:
        result = run_script("arxiv_atom.py", fixture("arxiv_feed.xml"))
        entry = json.loads(result.stdout)["entries"][0]
        self.assertEqual(entry["title"], "Attention Is All You Need")
        self.assertNotIn("\n", entry["abstract"])

    def test_absent_arxiv_doi_is_none_not_invented(self) -> None:
        result = run_script("arxiv_atom.py", fixture("arxiv_feed.xml"))
        entry = json.loads(result.stdout)["entries"][0]
        self.assertIsNone(entry["doi"])
        self.assertIsNone(entry["journal_ref"])

    def test_error_feed_exits_3(self) -> None:
        """arXiv sends this with HTTP 200 and totalResults 1."""
        result = run_script("arxiv_atom.py", fixture("arxiv_error.xml"))
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("start must be an integer", result.stderr)

    def test_rate_limited_plain_text_body_exits_5(self) -> None:
        """arXiv answers a throttled caller with 14 bytes of plain text, not XML."""
        result = run_script("arxiv_atom.py", fixture("arxiv_rate_limited.txt"))
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertIn("throttling", result.stderr)
        self.assertIn("three seconds", result.stderr)

    def test_non_xml_body_reports_what_it_actually_got(self) -> None:
        result = run_script("arxiv_atom.py", fixture("openalex_work.json"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("first 100 bytes", result.stderr)

    def test_empty_feed_is_reported_as_a_genuine_no_match(self) -> None:
        result = run_script("arxiv_atom.py", fixture("arxiv_empty.xml"))
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["total_results"], 0)
        self.assertEqual(payload["returned"], 0)
        self.assertIn("not found in arXiv", payload["note"])

    def test_query_as_executed_is_reported(self) -> None:
        """An unknown field prefix is silently rewritten to `all:` upstream."""
        result = run_script("arxiv_atom.py", fixture("arxiv_rewritten_query.xml"))
        payload = json.loads(result.stdout)
        self.assertIn("all:badfield:xyz", payload["query_as_executed"])

    def test_ids_only_strips_versions(self) -> None:
        result = run_script("arxiv_atom.py", fixture("arxiv_feed.xml"), "--ids-only")
        self.assertEqual(result.stdout.strip(), "1706.03762")

    def test_split_version_leaves_unversioned_ids_alone(self) -> None:
        self.assertEqual(arxiv_atom.split_version("2103.15348"), ("2103.15348", None))
        self.assertEqual(arxiv_atom.split_version("2103.15348v12"), ("2103.15348", "12"))
        self.assertEqual(arxiv_atom.split_version("hep-th/9901001"), ("hep-th/9901001", None))

    def test_id_from_url_is_scheme_agnostic(self) -> None:
        self.assertEqual(arxiv_atom.id_from_url("http://arxiv.org/abs/1706.03762v7"), "1706.03762v7")
        self.assertEqual(arxiv_atom.id_from_url("https://arxiv.org/abs/1706.03762v7"), "1706.03762v7")

    def test_legacy_arxiv_id_keeps_archive_and_version(self) -> None:
        self.assertEqual(
            arxiv_atom.id_from_url("https://arxiv.org/abs/hep-th/9901001v2"),
            "hep-th/9901001v2",
        )

    def test_xml_error_page_is_not_an_empty_atom_feed(self) -> None:
        with patch.object(
            arxiv_atom, "read_input", return_value="<html><body>Blocked</body></html>"
        ), patch("sys.stderr", new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as caught:
                arxiv_atom.main(["-"])
        self.assertEqual(caught.exception.code, 1)


class OpenAlexAbstractTests(unittest.TestCase):
    def test_abstract_is_reconstructed_in_position_order(self) -> None:
        text, anomalies = openalex_abstract.reconstruct(
            {"Despite": [0], "growing": [1], "interest": [2], "in": [3], "OA": [4]}
        )
        self.assertEqual(text, "Despite growing interest in OA")
        self.assertEqual(anomalies, [])

    def test_duplicate_positions_keep_both_tokens(self) -> None:
        """The naive {position: word} inversion silently drops one of these."""
        text, anomalies = openalex_abstract.reconstruct({"alpha": [0], "beta": [0], "gamma": [1]})
        self.assertIn("alpha", text)
        self.assertIn("beta", text)
        self.assertIn("gamma", text)
        self.assertTrue(any("more than one token" in note for note in anomalies))

    def test_gaps_in_the_index_are_reported(self) -> None:
        _, anomalies = openalex_abstract.reconstruct({"first": [0], "last": [5]})
        self.assertTrue(any("absent from the index" in note for note in anomalies))

    def test_non_integer_positions_are_reported_not_crashed_on(self) -> None:
        text, anomalies = openalex_abstract.reconstruct({"word": ["x"], "real": [0]})
        self.assertEqual(text, "real")
        self.assertTrue(any("non-integer position" in note for note in anomalies))

    def test_empty_index_yields_empty_text(self) -> None:
        self.assertEqual(openalex_abstract.reconstruct({}), ("", []))

    def test_sparse_abstract_does_not_allocate_the_missing_positions(self) -> None:
        text, notes = openalex_abstract.reconstruct({"start": [0], "end": [10**12], "bad": [-1]})
        self.assertEqual(text, "start end")
        self.assertTrue(any("999999999999 position" in note for note in notes))
        self.assertTrue(any("negative position" in note for note in notes))

    def test_single_work_payload(self) -> None:
        result = run_script("openalex_abstract.py", fixture("openalex_work.json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["with_abstract"], 1)
        self.assertIn("Open Access", payload["works"][0]["abstract"])

    def test_list_response_payload(self) -> None:
        result = run_script("openalex_abstract.py", fixture("openalex_list.json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["count"], 2)

    def test_missing_index_distinguishes_no_abstract_from_select_exclusion(self) -> None:
        result = run_script("openalex_abstract.py", fixture("openalex_no_abstract.json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        work = json.loads(result.stdout)["works"][0]
        self.assertIsNone(work["abstract"])
        self.assertIn("`select=`", work["abstract_warnings"][0])

    def test_text_only_fails_loudly_when_nothing_reconstructs(self) -> None:
        result = run_script(
            "openalex_abstract.py", fixture("openalex_no_abstract.json"), "--text-only"
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("no abstracts", result.stderr)

    def test_works_from_rejects_a_bare_scalar(self) -> None:
        with self.assertRaises(_common.InputError):
            openalex_abstract.works_from("not a work")

    def test_works_from_rejects_an_api_error_body(self) -> None:
        with self.assertRaises(_common.InputError):
            openalex_abstract.works_from({"error": "rate limit exceeded"})


class PaginateTests(unittest.TestCase):
    """The arithmetic and stop conditions that made walks wrong before."""

    def test_only_the_ai_scope_adapters_remain(self) -> None:
        self.assertEqual(sorted(paginate.APIS), ["crossref", "openalex"])

    def test_openalex_stops_on_an_empty_page(self) -> None:
        page = paginate._openalex_parse({"meta": {"count": 5, "next_cursor": "X"}, "results": []}, "*")
        self.assertIsNone(page.next_state)

    def test_openalex_continues_on_a_new_cursor(self) -> None:
        page = paginate._openalex_parse(
            {"meta": {"count": 5, "next_cursor": "X"}, "results": [{"id": "W1"}]}, "*"
        )
        self.assertEqual(page.next_state, "X")
        self.assertEqual(page.total, 5)

    def test_openalex_surfaces_the_reported_cost(self) -> None:
        page = paginate._openalex_parse(
            {"meta": {"count": 5, "next_cursor": "X", "cost_usd": 0.001}, "results": [{"id": "W1"}]},
            "*",
        )
        self.assertTrue(any("cost_usd" in note for note in page.notes or []))

    def test_crossref_stops_on_an_empty_page(self) -> None:
        page = paginate._crossref_parse(
            {"message": {"total-results": 7, "next-cursor": "X", "items": []}}, "*"
        )
        self.assertIsNone(page.next_state)
        self.assertEqual(page.total, 7)

    def test_crossref_short_final_page_stops_even_if_cursor_is_present(self) -> None:
        page = paginate._crossref_parse(
            {
                "message": {
                    "total-results": 1,
                    "items-per-page": 100,
                    "items": [{"DOI": "10.1/example"}],
                    "next-cursor": "same",
                }
            },
            "same",
        )
        self.assertIsNone(page.next_state)

    def test_crossref_sample_is_not_a_paginated_query(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "sample"):
            paginate._crossref_url("sample=5", "*", 100)

    def test_api_errors_cannot_be_reported_as_empty_searches(self) -> None:
        for parser in (paginate._openalex_parse, paginate._crossref_parse):
            with self.subTest(parser=parser.__name__), self.assertRaises(RuntimeError):
                parser({"error": "request rejected"}, "*")

    def test_url_builders_override_conflicting_pagination_and_preserve_encoding(self) -> None:
        from urllib.parse import parse_qs, urlsplit

        url = paginate._openalex_url(
            "search=alpha%26beta&per_page=999&page=5&cursor=old", "new+cursor=", 999
        )
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["search"], ["alpha&beta"])
        self.assertEqual(params["per_page"], ["100"])
        self.assertEqual(params["cursor"], ["new+cursor="])
        self.assertNotIn("page", params)
        url = paginate._crossref_url("query=alpha&rows=999&offset=20&cursor=old", "new+cursor=", 2)
        params = parse_qs(urlsplit(url).query)
        self.assertEqual(params["rows"], ["2"])
        self.assertEqual(params["cursor"], ["new+cursor="])
        self.assertNotIn("offset", params)

    def test_every_api_declares_a_delay_and_a_query_format(self) -> None:
        for name, api in paginate.APIS.items():
            with self.subTest(api=name):
                self.assertGreater(api.delay, 0, "an API with no delay would be parallelized by accident")
                self.assertTrue(api.note)

    def test_final_page_overshoot_is_an_explained_bound(self) -> None:
        payload = {
            "meta": {"count": 3, "next_cursor": None},
            "results": [{"id": f"W{i}"} for i in range(3)],
        }
        with patch.object(paginate, "fetch", return_value=payload):
            records, summary, _ = paginate.walk(
                paginate.APIS["openalex"],
                "search=x",
                page_size=100,
                max_records=2,
                max_calls=1,
                verbose=False,
            )
        self.assertEqual(len(records), 2)
        self.assertTrue(summary.stopped_at_limit)
        self.assertTrue(summary.ok)
        self.assertFalse(summary.complete)

    def test_a_walk_that_ends_short_of_the_total_is_not_ok(self) -> None:
        payload = {"meta": {"count": 10, "next_cursor": None}, "results": [{"id": "W1"}]}
        with patch.object(paginate, "fetch", return_value=payload):
            _, summary, _ = paginate.walk(
                paginate.APIS["openalex"],
                "search=x",
                page_size=100,
                max_records=1000,
                max_calls=5,
                verbose=False,
            )
        self.assertFalse(summary.ok)

    def test_network_error_does_not_echo_key_or_error_body(self) -> None:
        import urllib.error

        url = "https://api.openalex.org/works?api_key=SECRET"
        error = urllib.error.HTTPError(url, 403, "SECRET", {}, io.BytesIO(b"SECRET"))
        with patch.object(paginate.urllib.request, "urlopen", side_effect=error):
            with self.assertRaises(RuntimeError) as caught:
                paginate.fetch(url)
        self.assertNotIn("SECRET", str(caught.exception))
        self.assertIn("HTTP 403", str(caught.exception))

    def test_query_credential_is_redacted_in_completed_output(self) -> None:
        with patch.object(
            paginate, "walk", return_value=([], _common.Reconciliation(expected=0), [])
        ), patch("sys.stdout", new_callable=io.StringIO) as output:
            self.assertEqual(
                paginate.main(["--api", "openalex", "--query", "search=x&api_key=SECRET"]), 0
            )
        self.assertNotIn("SECRET", output.getvalue())
        self.assertIn("REDACTED", json.loads(output.getvalue())["query"])

    def test_dry_run_makes_no_request(self) -> None:
        result = run_script(
            "paginate.py", "--api", "crossref", "--query", "query.bibliographic=transformer", "--dry-run"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["first_url"].startswith("https://api.crossref.org/works?"))

    def test_list_apis_needs_no_other_argument(self) -> None:
        result = run_script("paginate.py", "--list-apis")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(json.loads(result.stdout)), sorted(paginate.APIS))

    def test_missing_required_arguments_exit_2(self) -> None:
        result = run_script("paginate.py", "--api", "openalex")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--list-apis", result.stderr)

    def test_nonpositive_bounds_are_rejected(self) -> None:
        for flag in ("--max-records", "--max-calls", "--page-size"):
            with self.subTest(flag=flag):
                result = run_script(
                    "paginate.py", "--api", "openalex", "--query", "search=x", flag, "0", "--dry-run"
                )
                self.assertEqual(result.returncode, 1)


class StructureTests(unittest.TestCase):
    """Local stand-ins for the upstream skill_contract checks."""

    def setUp(self) -> None:
        self.skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

    def test_every_reference_file_is_linked_from_skill_md(self) -> None:
        for reference in sorted((SKILL_ROOT / "references").glob("*.md")):
            with self.subTest(reference=reference.name):
                self.assertIn(f"references/{reference.name}", self.skill_md)

    def test_every_linked_reference_exists(self) -> None:
        for name in sorted(set(re.findall(r"references/([A-Za-z0-9_.-]+\.md)", self.skill_md))):
            with self.subTest(reference=name):
                self.assertTrue((SKILL_ROOT / "references" / name).is_file())

    def test_every_script_is_documented_in_skill_md(self) -> None:
        for script in sorted(SCRIPTS.glob("*.py")):
            if script.name == "_common.py":
                continue
            with self.subTest(script=script.name):
                self.assertIn(f"scripts/{script.name}", self.skill_md)

    def test_paginate_covers_every_api_it_advertises(self) -> None:
        for name in paginate.APIS:
            with self.subTest(api=name):
                self.assertIn(name, self.skill_md.lower())

    def test_scripts_parse(self) -> None:
        for script in sorted(SCRIPTS.glob("*.py")):
            with self.subTest(script=script.name):
                ast.parse(script.read_text(encoding="utf-8"), filename=str(script))


if __name__ == "__main__":
    unittest.main()
