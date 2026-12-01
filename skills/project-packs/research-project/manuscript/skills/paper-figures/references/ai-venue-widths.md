# AI venue figure widths

The table started from the "Publication Style Quick Reference" in
github.com/Orchestra-Research/AI-Research-SKILLs `20-ml-paper-writing/academic-plotting` (MIT,
(c) 2025 Claude AI Research Skills Contributors). Every row was then checked against the venue's
official LaTeX kit on 2026-12-01, by reading `\textwidth` and `\columnsep` in the style file:
column width = (text width − column separation) / 2. One upstream row was wrong and is corrected
below; the CVPR row was added here.

| Venue (kit checked) | Column width | Full text width | Status |
|---|---|---|---|
| NeurIPS 2026 (`neurips_2026.sty`, Formatting_Instructions_For_NeurIPS_2026.zip) | single-column layout | 5.5 in (139.7 mm) | verified; matches upstream |
| ICML 2026 (`icml2026.sty`, media.icml.cc ICML2026 style zip) | 3.25 in (82.55 mm) | 6.75 in (171.45 mm) | verified; matches upstream |
| ICLR 2026 and 2027 (`iclr2026_conference.sty`, `iclr2027_conference.sty`, github.com/ICLR/Master-Template) | single-column layout | 5.5 in (139.7 mm) | verified; matches upstream |
| ACL / *ACL via ARR (`acl.sty`, github.com/acl-org/acl-style-files: A4, 2.5 cm margins, 0.6 cm column gap) | 7.7 cm ≈ 3.03 in | 16.0 cm ≈ 6.30 in | verified; **corrected** (upstream said 3.3 in and 6.8 in) |
| AAAI 2027 (`aaai2027.sty`, aaai.org/authorkit27) | 3.3125 in (84.1 mm) | 7.0 in (177.8 mm) | verified; upstream rounded the column to 3.3 in |
| CVPR (`cvpr.sty`, github.com/cvpr-org/author-kit) | 3.28 in (83.3 mm) | 6.875 in (174.6 mm) | verified; not in upstream |

**Not checked**: ICCV, ECCV (Springer LNCS), 3DV, CoRL, RSS, ICRA, IROS, RA-L, Interspeech, ICASSP,
MLSys, COLM, SIGGRAPH, TMLR, JMLR and TPAMI. For these, read `\textwidth` and `\columnsep` (or
the geometry options) in the current year's official kit before setting a figure size, and add
the row here with its source and date.

Kits change between years. Before a deadline, open this year's style file and confirm the width.

## Using the widths

- Set the figure size to the final printed size and never scale afterwards: a figure for an ICML
  column is `figsize=(3.25, h)` in inches; a full-width ICML figure in `figure*` is
  `figsize=(6.75, h)`. In LaTeX, include it at `width=\linewidth` (column) or `\textwidth`
  (`figure*`), which then matches.
- For a vector schematic, pass the same widths to the audit:
  `--max-width-mm 171.45 --target-width-mm 82.55 --target-width-mm 171.45` for ICML.
- None of these kits sets a minimum size for text inside figures. A working convention, not a
  rule: keep figure text at 7–9 pt at final size and never below 6 pt, in the body font or one
  sans-serif used across all figures.
- Export vector PDF for plots and diagrams; raster only for images and video frames, at a
  resolution that survives the final width.
