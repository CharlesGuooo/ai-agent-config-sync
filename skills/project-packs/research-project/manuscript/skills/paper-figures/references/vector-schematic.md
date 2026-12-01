# Vector schematic route: drawing Figure 1 and the method overview

> Adapted from github.com/Yuan1z0825/nature-skills `skills/nature-figure`
> (`references/vector-schematic-workflow.md` and `references/vector-schematic-style-rules.md`,
> Apache-2.0). Changes: the canvas and type sizes come from the AI venue instead of Nature's
> 89/183 mm and 5–7 pt; the image-model route, the Python/R backend gate and the nature-shared
> links were removed; TikZ and draw.io were added as equal routes; the two files were merged.

Use this route for a **hand-built, editable vector figure**: the Figure 1 teaser's schematic part,
a method overview, a system or agent architecture, a pipeline, a training-versus-inference split.
What to draw comes first, from `conceptual-figures.md`; this file is how to draw it. It plots no
data, so quantitative panels go through the data-plot layers instead.

There is **no image-generation route** here. An image model cannot keep labels, arrows and boxes
true to the method, and an AI-generated architecture figure reads as a red flag to reviewers.

## Why vector

A figure drawn as SVG (or TikZ, or draw.io) keeps live text and shapes, so a label can change
without regenerating anything, and the final-size checks below become computable instead of a
matter of eyeballing a bitmap.

## 1. Write a brief and get it confirmed

Before drawing, write a short brief in the user's language and have the user confirm it. Infer
first and ask second: ask only what changes the structure and cannot be read from the material,
at most three points in one message, each phrased as your guess plus the alternative.

The brief states:

1. What the figure is: the system, its scope (whole system, one subsystem, one path), where it
   sits in the paper, column or full width.
2. Every component with its exact label, one clause on its job, its container, and a tag:
   **new** (the paper's contribution), existing, or external.
3. The main path as numbered steps ("from, to, what moves"), then secondary flows, and which of
   them are control, feedback or optional.
4. The one point the figure argues, and where the eye should start.
5. Layout and style intent, including whether a legend and step numbers are used.
6. Three to five assumptions to confirm, each with its source.
7. A caption draft that walks the numbered steps.

Keep component labels identical to the manuscript's own terms. Never add a box or an arrow that
the brief does not contain.

**Check the brief against the implementation**, not only the manuscript draft: for every component
and edge, find the code, configuration or methods text that does it, and note under which
condition it runs (for example, which ablation arm has the tool). A label such as "used for every
query" or an arrow from one module to another is a claim; drop it or rephrase it when the source
does not support it, and tell the user.

## 2. Fix the canvas from the venue

Take the width from `ai-venue-widths.md`: the column width for a single-column figure, the full
text width for `figure*` or a single-column venue. Draw at final size: set `width` and `height`
with units and a matching `viewBox`, so one drawing unit is one point and every size in the file
is a print size.

AI venue kits set no figure-text minimum. A working convention for these venues, not a venue rule:
labels at 7–9 pt at final size, never below 6 pt, in the paper's body font or a clean sans-serif
used consistently across every figure.

## 3. Pick the arrangement

Choose by the structure of the content, not by taste:

| Content | Arrangement |
|---|---|
| Stages in order | left-to-right or top-down pipeline |
| Tiers or phases (training vs inference, offline vs online) | stacked layers, one container per tier |
| A hub and its workers | central node with fan-out |
| Cycle or feedback | loop with one dashed return edge |
| An agent that calls tools | the agent's own loop at the hub; tools as callees around it (see "Agent and tool diagrams") |
| Alternatives or before/after | side-by-side panels with identical structure |

Budget: about 13 labelled boxes for a column-width figure, about 20 for full width. If the brief
is heavier, merge boxes, show a repeated unit once with a `×N` mark, or move detail to a second
figure. Never shrink text below the floor to fit more.

## 4. Draw it

- **SVG**: one group per component with a stable `id` (`n:encoder`, `e:retrieve`,
  `c:inference`) wrapping its shape and its `<text>`, so later edits map back to the brief.
- **TikZ**: one named node per component, styles defined once in the preamble; compile to PDF,
  then convert to SVG (for example with `pdf2svg` or Inkscape) for the audit.
- **draw.io**: use `drawio-skill` (dev-project pack) when it is installed; export SVG with text
  kept as text for the audit.
- In every route: text stays text; no gradients, filters, drop shadows, scripts or external
  references; embed any bitmap as a data URI; size each box from the measured label width plus
  padding rather than guessing.

## 5. Check, look, fix

1. Run the audit on the SVG, from the paper-figures directory, with the venue's numbers. For
   NeurIPS (single column, 5.5 in = 139.7 mm):

   ```bash
   python scripts/audit_svg_schematic.py figure.svg \
     --min-pt 6 --max-pt 9 --max-width-mm 139.7 --target-width-mm 139.7
   ```

   For a two-column venue, pass both widths: `--target-width-mm <column> --target-width-mm <full>`.
   The audit checks final-size text, canvas width, off-canvas text and forbidden constructs. A
   non-zero exit blocks delivery.
2. Render the SVG to PNG at final size and look at it. The audit cannot see overlaps between
   boxes, crossing arrows, or a label touching a line.
3. Walk the brief: every component and flow is present, the main path reads in order, the new
   component is the visual accent, and the numbered steps match the caption.
4. Fix, then repeat from step 1 until the audit passes and every remaining warning is deliberate.
   Do this after every revision, not only before delivery: render the changed figure at final
   size, crop the region you edited, and look for overlaps, clipped text, loose lines and arrows
   ending on the wrong box before reporting the revision as done.

## 6. Deliver

Hand over the SVG (or `.tex` / `.drawio` source), a PDF exported from it, a PNG preview, the
caption draft, the assumption list from the brief, and one line on how to edit (element ids match
the brief). Say which fonts the figure uses; embed or outline nothing silently. Treat the figure
as a draft until the author has reviewed the science.

## Style rules

These bend only when the figure's own story needs it; say so in the brief when one is bent.

### Type

- One family, at most three sizes. Use it for every label, including mathematics and code names
  (with a matching monospace).
- Bold only top-level group or layer names; box titles and labels stay regular. A monospace face
  reads a size larger than the text face.
- All text in one dark ink. Colour in text only where it carries a meaning the figure states (an
  error path, the highlighted component).
- Give each box its name and, where the reader needs it, one short line on its job. A box holding
  a paragraph reads as crowded; move the rest to the caption.
- Labels are the manuscript's own terms, spelled and capitalised as in the text.
- Text stays live. Do not outline it, and do not use a glyph the font lacks.
- Centre each label in its box, and size the box from the label, not the other way round.

### Colour

- White canvas. At most two saturated fills, and exactly one accent that marks the paper's new
  component.
- Pale or grey fills for existing parts; white with a grey outline for external systems.
- Red only for errors, bottlenecks or a highlighted path.
- Dark text on pale fills, white text only on dark accents. Never rely on colour alone: pair it
  with a label, shape or line style so the figure survives greyscale and colour-vision
  differences.
- No rainbow categorical fills, gradients, 3D or drop shadows.

### Lines and arrows

- Every directed edge has an arrowhead; the main path is the heaviest line.
- Solid means data or control that always flows. Dashed carries exactly one meaning per figure
  (feedback, or a group boundary), never two.
- Orthogonal routes for structure; curves only for feedback.
- Where two unconnected lines must cross, let them cross plainly; mark a real branch point with a
  small dot.
- Attach a connector at the middle of the side it meets; prefer straight connectors and at most
  one bend. Move boxes before adding bends.
- Never run a connector along a box edge or another line; no line passes through a label; arrows
  end on a container boundary only when the whole group is the endpoint.

### Structure

- Nest at most three levels; a container is never filled darker than its children.
- Equal gaps in a row, edges snapped to a grid; boxes playing the same role share width and
  top and bottom edges.
- Place a container title in the headroom above its first box.
- Show repetition with `×N` or two offset boxes, not N copies.
- Pick one direction and keep the main path monotone along it.

### Legend and numbering

- Add a legend only when more than four fills, line styles or icons carry meaning and the caption
  cannot explain them; place it within one box-width of what it decodes.
- Circled numbers on the main path, matching the caption's walkthrough.

### Agent and tool diagrams

- Draw an LLM agent as what it is: a loop that iterates. Show its own cycle (reason, call a tool,
  read the result) with the agent at its centre, and step marks or a repeat sign so the reader
  sees many rounds, not one pass.
- Draw the tools as things the agent calls: calls leave the tool-call station, results come back
  to the observation station; group tools by module and connect each module once.
- A retrieval step is a tool call like the others, not a separate stage before the agent.
- Do not chain the agent and its tools as stages of a pipeline.
- Name the model the agent runs on when the paper compares models or harnesses.

## Common failures

| Failure | Fix |
|---|---|
| Too many boxes for the width | Merge, show once with `×N`, or split into two figures |
| Several things in the accent colour | Keep one accent: the new component |
| Dashed used for two meanings | Give one meaning a dotted line or a solid frame |
| Text below the floor | Reduce content, never the type |
| Arrow touching a title or crossing a label | Reroute or move the label |
| Decisions made silently | Record them as assumptions in the brief |
| The figure implies behaviour the system lacks | Check each component, edge and label against the code or methods |
| An agent drawn as one stage of a pipeline | Draw its loop; draw the tools as callees |
| A connector that winds around boxes | Move the boxes so it runs straight, with at most one bend |
| Constraints that cannot all hold | Say which conflict and ask which to keep |

The structure of this route (a confirmed brief, final-size drawing, a check loop) follows the
approach of the MIT-licensed FigGenie skill (github.com/Sleepy-Avacado/FigGenie), as the upstream
file credits; nothing of FigGenie is redistributed here.
