---
name: paper-figures
description: >-
  Makes a paper's figures. Data plots in matplotlib (chart choice, house style, venue widths,
  colorblind and grayscale survival, multi-panel layout, export with provenance) and conceptual
  figures: the Figure 1 teaser and the method-overview diagram, drawn as editable vector (SVG,
  TikZ, draw.io), never by an image generator, because an AI-generated architecture figure is a
  reviewer red flag. Use for "画个图", "论文配图", "画 Figure 1", "方法框架图", "figure for the
  paper", "make this figure publication-ready", "draw the method overview", "NeurIPS figure
  width", "colorblind-safe palette", "multi-panel figure". Not for slides or posters, interactive
  web plots, or exploratory plots with no publication target.
license: Mixed by file; MIT, Apache-2.0 and CC BY-NC 4.0 (see metadata.source)
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
compatibility: "offline — matplotlib, seaborn, numpy, pandas, scipy, Pillow (see requirements.txt); optional SciencePlots, kaleido, pypdf; the SVG audit is stdlib only. No network, no credentials."
metadata:
  category: research
  tags: [matplotlib, figures, figure-1, method-overview, vector, publication, venue-widths]
  source: >-
    Merged from six upstreams; nothing paid and nothing that generates images. (1) House style:
    references/api.md, common-patterns.md, demos.md, design-theory.md and tutorials.md, verbatim
    from github.com/ChenLiu-1996/figures4papers (Chen Liu), which is licensed CC BY-NC 4.0 since
    2026-09-06 (commit 3c181f8). They are non-commercial, each carries that notice, and the MIT
    terms of the rest of this skill do not cover them. (2) Journal compliance:
    references/journal-workflow.md, journal_requirements.md, publication_guidelines.md,
    color_palettes.md, matplotlib_examples.md, sources.md, seven scripts and the assets, from
    github.com/K-Dense-AI/scientific-agent-skills skills/scientific-visualization v1.4 (MIT, K-Dense
    Inc.), without its Citing section or its Cell Press, PLOS, BMC and ACS profiles. (3) Chart
    choice: chart_selection.md and six more references plus six scripts, verbatim from
    github.com/Haojae/scipilot-figure-skill (MIT, (c) 2026 Haojae). (4) Conceptual figures:
    references/vector-schematic.md and scripts/audit_svg_schematic.py, adapted from
    github.com/Yuan1z0825/nature-skills skills/nature-figure (Apache-2.0); each file lists its
    changes. (5) references/data-fidelity.md rules 1-7, adapted from github.com/HughYau/AcademicForge
    skills/claude-science/figure-style (Apache-2.0). (6) references/ai-venue-widths.md, from
    github.com/Orchestra-Research/AI-Research-SKILLs 20-ml-paper-writing/academic-plotting (MIT),
    checked against the official kits. references/conceptual-figures.md is this repo's own.
---

> **Vendored content.** Two things that only make sense with that context:
>
> - In the house-style references, **"this repository" always means figures4papers upstream**,
>   never this config repo. Those five files are **CC BY-NC 4.0**, not MIT.
> - **`references/api.md` is a specification to implement, not a package to import.** There is
>   no `pip install`, and no module defines `apply_publication_style`, `make_grouped_bar` or
>   `finalize_figure` as `api.md` describes them. Write those helpers into the plotting script you
>   generate, matching the signatures in `api.md`. Do not emit an import for them.

# Paper figures

Four layers, answering four different questions. Read the one the request is actually about; do
not preload them all.

| Layer | The question it answers | Start here |
|---|---|---|
| **Chart choice** | What should it **plot**? Profile the data first, then pick the chart from what the data is — and push back when the requested chart is wrong for it. | [references/chart_selection.md](references/chart_selection.md) |
| **House style** | What should it **look** like? A concrete published-paper look with a fixed semantic palette (`#0F4D92` blue = proposed method, greens = gains, reds = baselines), ultra-wide multi-metric panels, a dedicated legend axis, black bar edges plus hatch. | [references/tutorials.md](references/tutorials.md) |
| **Venue compliance** | What is **allowed**? Widths for NeurIPS, ICML, ICLR, ACL, AAAI and CVPR; journal profiles; resolution and format; export with a provenance record. | [references/ai-venue-widths.md](references/ai-venue-widths.md) for conferences, [references/journal-workflow.md](references/journal-workflow.md) for journals |
| **Conceptual figures** | What should **Figure 1** and the **method overview** show, and how are they drawn as editable vector figures? | [references/conceptual-figures.md](references/conceptual-figures.md), then [references/vector-schematic.md](references/vector-schematic.md) |

Most data figures need the first three. Chart choice comes first and is the one people skip: the
question is not "what chart do you want" but **what do you want this figure to convince the reader
of**. When house style and the venue conflict, **the venue wins** — a beautiful figure at the wrong
width gets sent back.

Conceptual figures are drawn deliberately, from a confirmed brief, as SVG, TikZ or draw.io. **Never
generate them with an image model**: it cannot keep labels and arrows true to the method, and an
AI-generated architecture figure is a reviewer red flag at NeurIPS and ICLR.

## Do not plot first

The order is: profile → choose → style → plot at final size → QA → export.

```bash
python scripts/profile_data.py <data>     # what IS this data
python scripts/visual_qa.py <figure.png>  # what is wrong with the render
```

`visual_qa.py` catches deterministically what a description cannot: missing glyphs, clipped text,
overlapping ticks. **Then look at the PNG yourself** — read the rendered image and check the
perceptual things no linter sees: a legend covering data, misaligned subplot labels, whether the
series are still separable in grayscale.

*If your agent cannot read images*, skip the look-at-it step, say so rather than claiming the
figure passed visual review, and fall back to `check_figure.py` plus
[references/publication_checklist.md](references/publication_checklist.md).

[references/viz_pitfalls.md](references/viz_pitfalls.md) carries the hard bans — no mean bars for
n < 10, no pie charts, no dual Y-axis, no rainbow colormaps, no truncated Y axes, no lines
connecting categorical points.

`scripts/README.md` disambiguates the three script lineages; read it before picking between
similarly-named scripts.

## Two rules about the data, before anything is drawn

1. **Plot only from data files you can name.** Every plotted value is read by the script from a
   results file (a metrics JSON, an evaluation log, a CSV the run wrote), never typed in from
   memory, a draft or the paper's own table. If the project keeps run records, it is a file a
   recorded run produced. Record the path in the export manifest
   (`export_figure(..., provenance={"raw_data": ...}, write_manifest=True)`).
2. **Disclose how qualitative samples were chosen.** For any grid of generated images, videos, 3D
   assets, rollouts or model outputs, say whether the samples are random (from which pool, which
   seed) or curated (by what criterion, from how many candidates), and which seeds, checkpoints
   and prompts produced them. A curated sample presented as typical is a misleading figure.

[references/data-fidelity.md](references/data-fidelity.md) has these two and seven more: excluded
rows, comparable arms, claim-titles that must hold for every row, n and the unit, one number per
claim.

## The four rules worth having in context before you open anything

These come up in nearly every figure and are cheap to state, so they live here rather than
behind a pointer.

1. **Plot at final print size.** matplotlib's point sizes are absolute. A 9 pt label in a figure
   later scaled to 50% becomes 4.5 pt on the page. Set `figsize` to the real width from
   [references/ai-venue-widths.md](references/ai-venue-widths.md) (an ICML column is 3.25 in;
   NeurIPS and ICLR text is 5.5 in) and never scale afterwards.
2. **Vector out, never JPEG.** PDF or EPS for submission, 300–600 dpi PNG only where a raster is
   required. JPEG artefacts around text and thin lines are visible at print resolution.
3. **Survive grayscale and colorblindness.** Colour may carry meaning, but never *only* colour —
   add linestyle, marker or hatch so the figure still reads when printed in black and white or
   seen by a reader with deuteranopia.
4. **An error bar without a definition is not evidence.** Every one must state what it is —
   SD, SEM, CI — along with *n* and its unit (seeds or evaluation items), the test, and any
   multiple-comparison correction. State it in the caption, not only in the methods.

## Reference map

| File | Open when |
|---|---|
| [references/conceptual-figures.md](references/conceptual-figures.md) | Deciding what Figure 1 or the method overview shows; the integrity checks before delivery |
| [references/vector-schematic.md](references/vector-schematic.md) | Drawing a schematic: brief, canvas, arrangement, style rules, the audit loop |
| [references/ai-venue-widths.md](references/ai-venue-widths.md) | Figure width for an AI conference |
| [references/data-fidelity.md](references/data-fidelity.md) | What a figure may do with the numbers; qualitative sample selection |
| [references/tutorials.md](references/tutorials.md) | End-to-end house-style walkthroughs — bar, trends, heatmap (CC BY-NC 4.0) |
| [references/api.md](references/api.md) | Helper signatures, `PALETTE`, validation rules (a spec to implement; CC BY-NC 4.0) |
| [references/common-patterns.md](references/common-patterns.md) | Layout patterns, legend panel, print-safe bars (CC BY-NC 4.0) |
| [references/design-theory.md](references/design-theory.md) | Typography, export policy, palette rationale (CC BY-NC 4.0) |
| [references/demos.md](references/demos.md) | Canonical `figure_*` demos in figures4papers upstream (CC BY-NC 4.0) |
| [references/journal-workflow.md](references/journal-workflow.md) | The journal-compliance workflow: honest encodings, scoped styles, export with provenance |
| [references/journal_requirements.md](references/journal_requirements.md) | Dated journal snapshots: Nature, Science, Elsevier, IEEE |
| [references/publication_guidelines.md](references/publication_guidelines.md) | Integrity, deceptive encodings, accessibility |
| [references/color_palettes.md](references/color_palettes.md) | Palette semantics, contrast, colorblind checking |
| [references/matplotlib_examples.md](references/matplotlib_examples.md) | Current Matplotlib, Seaborn and Plotly patterns |
| [references/sources.md](references/sources.md) | Official URLs and versions behind the journal layer |
| [references/chart_selection.md](references/chart_selection.md) | Which chart fits this data and this claim |
| [references/data_profiling.md](references/data_profiling.md) | What `profile_data.py` reports and how to read it |
| [references/viz_pitfalls.md](references/viz_pitfalls.md) | 18 named pitfalls, and the hard bans |
| [references/plot_recipes.md](references/plot_recipes.md) | Per-chart-type recipes |
| [references/journal_specs.md](references/journal_specs.md) | Per-journal dimension specs and CJK fonts (scipilot's table, in Chinese) |
| [references/visual_review.md](references/visual_review.md) | The perceptual checklist for looking at a rendered PNG |
| [references/publication_checklist.md](references/publication_checklist.md) | Pre-submission figure checklist |

## Scripts and assets

```bash
python scripts/style_presets.py --list                  # styles and palettes
python scripts/export_plan.py --publisher ieee --width single --figure-type combination
python scripts/image_metadata.py figure.pdf             # what was actually delivered
python scripts/audit_svg_schematic.py overview.svg --min-pt 6 --max-pt 9 \
  --max-width-mm 139.7 --target-width-mm 139.7          # a NeurIPS-width schematic
```

In a plotting script, use `style_presets.style_context(...)` for a scoped style and
`figure_export.export_figure(...)` to export with a manifest; `references/matplotlib_examples.md`
shows the import-path bootstrap. `assets/` holds `publication.mplstyle`, `nature.mplstyle`,
`presentation.mplstyle`, `color_palettes.py` and `publisher_profiles.json`. Load a style rather
than setting rcParams by hand — it is the difference between a figure that matches its siblings
and one that nearly does.

## When not to use this skill

Slides and posters belong to `scientific-slides`, `latex-posters` and `pptx-posters` (they reuse
the figures made here). Interactive and web-first plotting (Plotly dashboards, Altair, Bokeh),
exploratory plots with no publication target, GIS work, and software-architecture diagrams for
documentation (`drawio-skill`) are outside this skill.
