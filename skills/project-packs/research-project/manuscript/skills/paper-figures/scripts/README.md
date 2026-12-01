# Which script does what

Three lineages live here, merged from skills that each owned part of the job. They are
complementary, not alternatives, but two of the names mirror each other — read this before
picking one. Run every script from the paper-figures directory.

| Script | From | Use it for |
|---|---|---|
| `profile_data.py` | scipilot | **Run first.** Profiles the data so the chart type is chosen from what the data is, not from habit. |
| `setup_style.py` | scipilot | Style setup **with CJK font handling** (`list_cjk_fonts`, `configure_chinese_fonts`) and optional SciencePlots. Use when the figure has Chinese labels. |
| `style_presets.py` | scientific-visualization v1.4 | Scoped styles: `with style_context("default", palette_name="okabe_ito_on_white"):`, presets `default`, `nature`, `science`, `minimal`, `presentation`; `--list`, `--show`, `--write`. |
| `style_preview.py` | scientific-visualization v1.4 | Renders a preview of one style and palette. |
| `palette_audit.py` | scientific-visualization v1.4 | WCAG contrast against the background and grayscale separation of a palette. |
| `layout_tools.py` | scipilot | Multi-panel layout, panel labels, alignment. |
| `visual_qa.py` | scipilot | **The closed loop.** Renders a PNG and audits it — missing glyphs, clipped text, overlapping ticks. Then look at the PNG yourself with `Read`. |
| `check_figure.py` | scipilot | Static checks against the publication checklist. |
| `export_figure.py` | scipilot | Export **with a grayscale proof** — the variant that tells you whether the figure survives black-and-white print. |
| `figure_export.py` | scientific-visualization v1.4 | `export_figure(...)`: explicit, atomic export that refuses silent overwrite and writes a provenance manifest (`provenance={"raw_data": ...}`, `write_manifest=True`). |
| `export_plan.py` | scientific-visualization v1.4 | Plans and screens an export against dated **journal** profiles (`nature`, `science`, `elsevier`, `ieee`). AI conference widths are in `references/ai-venue-widths.md`. |
| `image_metadata.py` | scientific-visualization v1.4 | Inspects a delivered file: dimensions, DPI, alpha, PDF fonts. |
| `audit_svg_schematic.py` | nature-figure, modified | Audits a vector schematic (Figure 1, method overview) at final size: text size, canvas width, forbidden constructs. |
| `_common.py` | scientific-visualization v1.4 | Shared helpers for the v1.4 tools; not run directly. |

Rule of thumb: **scipilot's scripts decide and check; the v1.4 tools conform to a venue and
record provenance; the SVG audit checks conceptual figures.** Profile, choose, style, plot, QA,
then export. Tests for the modified SVG audit:
`python -m unittest discover -s scripts/tests -p "check_*.py"`.
