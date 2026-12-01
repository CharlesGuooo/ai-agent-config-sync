# Conceptual figures: Figure 1 and the method overview

Two figures shape a reader's first minute with a paper: **Figure 1**, on page 1 or the top of
page 2, and the **method overview**, at the head of the method section. Neither is a plot of a
results file, yet both make claims: about what the problem is, why current methods fail, and what
the method does. This file decides **what to draw**. [vector-schematic.md](vector-schematic.md)
decides **how to draw it**.

## Figure 1: choose the shape by what the contribution is

| Shape | What it shows | Use it when | Do not use it when |
|---|---|---|---|
| **Failure on a real input** | One concrete input from the task, what a current method returns, what this paper's method returns, with the error marked | The problem is visible on a single input: a wrong answer, a broken program, a failed grasp, a missed object | The difference only appears in aggregate statistics |
| **Mechanism contrast** | Two panels with identical layout: how prior work processes the input and where it breaks, then how this method processes it | The contribution is a structural change inside the method, not a better output on one example | Either panel needs the method section to be understood |
| **Results teaser** | One compact plot of the headline comparison, with a one-line reading guide | The headline gain is large, holds across seeds and benchmarks, and is the contribution | The gain is small or inside seed variance (page 1 is the worst place to show that), or the value of the work is qualitative |

Rules for every Figure 1:

- **It shows the running example.** The input in Figure 1 is the one the introduction uses and the
  method walkthrough and a case study return to. Figure 1 never gets an example of its own.
- **Real inputs, real outputs.** Use an input from the evaluation data and the outputs the methods
  actually produced, read from files you can name. Never draw an idealised or constructed output,
  and state how the example was chosen (see the selection rule in `SKILL.md`).
- **A teaser is a data figure.** Its numbers come from the results files and carry the same
  uncertainty as the results table.
- **The 30-second test.** Someone outside the project, given only the figure and its caption, can
  say what problem the paper attacks and why current methods fall short. If not, simplify.

## Method overview: choose the shape by how the method is organised

| Shape | What it shows | Use it when |
|---|---|---|
| **Pipeline** | Stages in one direction, each a named box with its sub-steps inside; the method's input at one end and its output at the other | The method is a sequence of transformations |
| **System** | A boundary around interacting components, with data and control flow and any feedback loops | Components run concurrently or call each other: an agent and its tools, a planner and executors |
| **Layered phases** | Two or three bands, such as training and inference or offline and online, with arrows between them | The phases behave differently and the difference matters to the claims |

Rules for every overview:

- **Box names are section names.** Each box carries the name of a method subsection, verbatim, so
  the reader can go from the box to the section that explains it.
- **The boundary is explicit.** The whole method's inputs and outputs are drawn where they enter
  and leave.
- **Hierarchy is visible.** Main components are larger or carry the accent; auxiliary ones are
  smaller or grey.
- **Every arrow is a claim about the implementation.** Check each against the code or the
  configuration before drawing it (vector-schematic.md, step 1).

## Integrity checks before delivery

Check these yourself, from the figure and the draft:

1. The shape fits the job: Figure 1 is not a pipeline diagram, and the overview is not a chart.
2. Every label is a real name from the paper. No "Module A", "Component X" or placeholder text.
3. Every box and arrow traces to code, configuration or method text; the figure shows nothing the
   system does not do.
4. The paper's method carries the highlight only where it actually wins. If it does not dominate
   a panel, do not dress it as if it did.
5. Any number in the figure comes from the results files and matches the tables.
6. The tool fits the figure: SVG, TikZ or draw.io for diagrams, matplotlib for plotted panels,
   never an image generator.

Ask the author to confirm these, which you cannot see on your own:

7. The Figure 1 example is the introduction's running example.
8. The figure and its caption claim no more than the paper does. If the project has a claims
   licence (`CLAIMS-LICENCE.md`, from `claim-calibration`), annotations and captions stay under it.

## Tools by figure

| Figure | First choice | Also fine |
|---|---|---|
| Figure 1 with mixed content: text, code, images, arrows | SVG by hand, or PowerPoint or Keynote exported to PDF | Figma, TikZ |
| Method overview | SVG, TikZ, or draw.io (`drawio-skill`, dev-project pack) | PowerPoint exported to PDF |
| A plotted panel inside either | matplotlib, through the data-plot layers of this skill | — |
| Never | AI image generators; screenshots of slides | — |

## Captions

The first sentence says what the figure shows and what it claims, not only its setup. Define every
abbreviation used inside the figure. For an overview, walk the numbered steps in order.
