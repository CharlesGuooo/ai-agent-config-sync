"""Tests for anon_check.py, the pre-release anonymisation pass.

Offline: every fixture is written to a temporary directory by the test itself.
Run with:  python -B -m unittest discover -s scripts/tests -p "check_*.py"
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import anon_check  # noqa: E402


class Scan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, rel, content):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        mode = "wb" if isinstance(content, bytes) else "w"
        with open(path, mode, **({} if mode == "wb" else {"encoding": "utf-8", "newline": "\n"})) as fh:
            fh.write(content)

    def kinds(self, identities=()):
        return {(f.path, f.kind) for f in anon_check.scan(self.root, identities, defaults=False)}

    def test_a_clean_tree_has_no_findings(self):
        self.put("train.py", "import torch\nprint('hello')\n")
        self.assertEqual(anon_check.scan(self.root, ["Alice Smith"], defaults=False), [])

    def test_an_identity_term_is_found_case_insensitively_on_word_boundaries(self):
        self.put("train.py", "# written by alice smith\nx = 1\n")
        self.put("other.py", "malice = 'not a name'\n")
        found = anon_check.scan(self.root, ["Alice Smith", "Alice"], defaults=False)
        self.assertIn(("train.py", 1, "identity"), {(f.path, f.line, f.kind) for f in found})
        self.assertNotIn("other.py", {f.path for f in found})

    def test_home_directory_paths_are_found(self):
        self.put("a.py", "DATA = '/home/asmith/data'\n")
        self.put("b.yaml", "root: C:\\Users\\asmith\\proj\n")
        self.put("c.sh", "cd /Users/asmith/x\n")
        self.put("d.json", '{"p": "C:/Users/asmith/y"}\n')
        kinds = self.kinds()
        for rel in ("a.py", "b.yaml", "c.sh", "d.json"):
            self.assertIn((rel, "path"), kinds, rel)

    def test_emails_are_found_but_placeholder_domains_are_not(self):
        self.put("a.py", "# contact a.smith@uni.edu\n")
        self.put("b.py", "# contact user@example.com\n")
        kinds = self.kinds()
        self.assertIn(("a.py", "email"), kinds)
        self.assertNotIn(("b.py", "email"), kinds)

    def test_git_metadata_is_found(self):
        self.put(".git/config", "[user]\n")
        self.put(".gitmodules", "[submodule]\n")
        kinds = self.kinds()
        self.assertIn((".git", "git"), kinds)
        self.assertIn((".gitmodules", "git"), kinds)

    def test_notebook_outputs_are_found(self):
        nb = {"cells": [{"cell_type": "code", "source": ["print(1)"],
                         "outputs": [{"output_type": "stream", "text": ["1\n"]}]}],
              "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
        self.put("demo.ipynb", json.dumps(nb))
        self.assertIn(("demo.ipynb", "notebook"), self.kinds())

    def test_notebook_without_outputs_is_clean(self):
        nb = {"cells": [{"cell_type": "code", "source": ["print(1)"], "outputs": []}],
              "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
        self.put("demo.ipynb", json.dumps(nb))
        self.assertNotIn(("demo.ipynb", "notebook"), self.kinds())

    def test_pdf_author_metadata_is_found(self):
        self.put("fig.pdf", b"%PDF-1.4\n1 0 obj << /Author (Alice Smith) /Creator (x) >> endobj\n%%EOF\n")
        self.assertIn(("fig.pdf", "metadata"), self.kinds())

    def test_copyright_lines_are_found(self):
        self.put("LICENSE", "MIT License\n\nCopyright (c) 2026 Alice Smith\n")
        self.assertIn(("LICENSE", "copyright"), self.kinds())

    def test_hidden_text_files_are_scanned_too(self):
        self.put("configs/.local_settings", "entity: alice-lab\n")
        self.assertIn(("configs/.local_settings", "identity"), self.kinds(["alice-lab"]))

    def test_binary_files_are_not_text_scanned(self):
        self.put("weights.bin", b"\x00\x01Alice Smith\x00")
        self.assertEqual(anon_check.scan(self.root, ["Alice Smith"], defaults=False), [])

    def test_accounts_named_in_urls_are_listed_for_review_not_failed(self):
        self.put("README.md", "See https://github.com/alice-lab/proj and https://huggingface.co/alice-lab/m\n")
        found = anon_check.scan(self.root, [], defaults=False)
        self.assertEqual([f for f in found if f.kind != "account"], [])
        self.assertEqual(anon_check.accounts(found), {"alice-lab": 2})

    def test_full_commit_hashes_are_listed_for_review_not_failed(self):
        # A public repository can be found from a full commit hash.
        self.put("REPRODUCE.md", "- Code: commit `" + "0123456789abcdef" * 2 + "01234567`\n")
        found = anon_check.scan(self.root, [], defaults=False)
        self.assertEqual({f.kind for f in found}, {"commit"})
        self.assertFalse(any(f.fails for f in found))


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", os.path.join(SCRIPTS, "anon_check.py"), *args],
            capture_output=True, text=True, encoding="utf-8", timeout=120)

    def test_exit_one_and_a_located_line_when_something_leaks(self):
        with open(os.path.join(self.root, "a.py"), "w", encoding="utf-8") as fh:
            fh.write("x = 1\n# by Alice Smith\n")
        result = self.run_cli(self.root, "--identity", "Alice Smith", "--no-defaults")
        self.assertEqual(result.returncode, 1)
        self.assertIn("a.py:2: identity", result.stdout)

    def test_exit_zero_when_only_accounts_remain(self):
        with open(os.path.join(self.root, "README.md"), "w", encoding="utf-8") as fh:
            fh.write("https://github.com/pytorch/pytorch\n")
        result = self.run_cli(self.root, "--no-defaults")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("pytorch", result.stdout)

    def test_exit_two_for_a_missing_directory(self):
        result = self.run_cli(os.path.join(self.root, "nope"), "--no-defaults")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
