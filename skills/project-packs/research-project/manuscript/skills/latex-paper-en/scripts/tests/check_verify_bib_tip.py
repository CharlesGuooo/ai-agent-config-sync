"""The verify_bib.py report must not print an unsourced error-rate figure.

Offline: the .bib fixture is written to a temporary directory by the test.
Run with:  python -B -m unittest discover -s scripts/tests -p "check_*.py"
"""

import os
import sys
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import verify_bib  # noqa: E402

BIB = """@inproceedings{vaswani2017attention,
  author = {Ashish Vaswani and Noam Shazeer},
  title = {Attention Is All You Need},
  booktitle = {Advances in Neural Information Processing Systems},
  year = {2017}
}
"""


class TipWording(unittest.TestCase):
    def test_entries_without_doi_get_a_tip_with_no_unsourced_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = os.path.join(tmp, "refs.bib")
            with open(bib, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(BIB)
            verifier = verify_bib.BibTeXVerifier(bib)
            report = verifier.generate_report(verifier.verify())
        self.assertIn("Verify entries without DOI/URL", report)
        self.assertNotRegex(report, r"\d+% error rate")


if __name__ == "__main__":
    unittest.main()
