"""Tests for scripts/audit_svg_schematic.py. Offline, stdlib only.

Run from the skill directory:  python -m unittest discover -s scripts/tests -p "check_*.py"
"""

from __future__ import annotations

import importlib.util
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "audit_svg_schematic.py"
SPEC = importlib.util.spec_from_file_location("audit_svg_schematic", SCRIPT)
assert SPEC and SPEC.loader
AUDIT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = AUDIT
SPEC.loader.exec_module(AUDIT)


def svg(width_mm: float, body: str) -> bytes:
    """A canvas of width_mm x 40 mm whose user unit is one point."""
    width_pt = width_mm * 72 / 25.4
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="40mm" '
        f'viewBox="0 0 {width_pt:.3f} {40 * 72 / 25.4:.3f}">{body}</svg>'
    ).encode("utf-8")


def kinds(result: dict) -> set[str]:
    return {finding["kind"] for finding in result["findings"]}


class RotatedLabelTests(unittest.TestCase):
    def test_rotated_label_is_audited_not_crashed(self) -> None:
        body = '<text x="20" y="20" font-size="7" transform="rotate(90 20 20)">Encoder</text>'
        result = AUDIT.audit_svg(svg(139.7, body), min_pt=6, max_pt=9, max_width_mm=139.7)
        self.assertTrue(result["auditable"])
        self.assertEqual(result["text_count"], 1)
        self.assertAlmostEqual(result["minimum_found_pt"], 7.0, places=3)


class TargetWidthTests(unittest.TestCase):
    BODY = '<text x="20" y="20" font-size="7">Policy</text>'

    def test_venue_width_is_accepted_when_declared(self) -> None:
        result = AUDIT.audit_svg(
            svg(139.7, self.BODY), min_pt=6, max_pt=9, max_width_mm=139.7, target_widths_mm=(139.7,)
        )
        self.assertNotIn("canvas.width", kinds(result))

    def test_default_targets_still_flag_a_non_nature_width(self) -> None:
        result = AUDIT.audit_svg(svg(139.7, self.BODY), min_pt=6, max_pt=9, max_width_mm=183)
        self.assertIn("canvas.width", kinds(result))

    def test_cli_accepts_repeated_target_widths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "overview.svg"
            path.write_bytes(svg(82.55, self.BODY))
            out = io.StringIO()
            with redirect_stdout(out):
                code = AUDIT.main([
                    str(path), "--min-pt", "6", "--max-pt", "9", "--max-width-mm", "171.45",
                    "--target-width-mm", "82.55", "--target-width-mm", "171.45", "--json",
                ])
        self.assertEqual(code, 0, out.getvalue())
        self.assertNotIn("canvas.width", out.getvalue())


class UpstreamBehaviourTests(unittest.TestCase):
    def test_text_below_floor_fails(self) -> None:
        body = '<text x="20" y="20" font-size="5">tiny</text>'
        result = AUDIT.audit_svg(svg(139.7, body), min_pt=6, max_pt=9, max_width_mm=139.7)
        self.assertIn("text.small", kinds(result))
        self.assertEqual(AUDIT.verdict(result), "FAIL")

    def test_external_reference_and_script_fail(self) -> None:
        body = '<image href="https://example.org/x.png"/><script>1</script>'
        result = AUDIT.audit_svg(svg(139.7, body), min_pt=6, max_pt=9, max_width_mm=139.7)
        self.assertIn("external-ref", kinds(result))
        self.assertIn("forbidden", kinds(result))

    def test_entity_declarations_are_refused(self) -> None:
        data = b'<!DOCTYPE svg [<!ENTITY x "y">]><svg xmlns="http://www.w3.org/2000/svg"/>'
        self.assertFalse(AUDIT.audit_svg(data)["auditable"])


if __name__ == "__main__":
    unittest.main()
