# Experiments Writing Guide

## Goal

Convince reviewers with complete evidence on effectiveness, causality, and practical value.

## Three Core Questions

1. Is the method better than strong baselines?
   - Run comparison experiments against strong and recent baselines.
   - Report standard metrics on the main benchmark(s).
   - Include SOTA or strongest public methods, not only weak baselines.
   - Keep protocol fair (same data split, preprocessing, and evaluation settings).
2. Which modules/design choices make the gain?
   - Run ablation studies for each key module/design choice.
   - Use remove/replace/disable variants and report delta to full model.
   - Include component interaction ablations when modules are coupled.
3. How far can the method generalize under harder settings?
   - Run demos/evaluations on harder or out-of-distribution settings.
   - Add stress-test scenarios (more complex scenes, rarer cases, noisier inputs, or stricter constraints).
   - Report both gains and failure modes to show realistic boundaries.

## Order Results as an Evidence Chain

Organise Results by what each subsection lets the reader infer, not as an inventory
(`setup -> benchmark -> ablation`). Each subsection answers one question, establishes one claim
the previous subsections did not, and raises the next question:

`observation -> open question -> targeted experiment -> comparison or perturbation -> local inference -> stronger claim -> next question`

Pick the shape that fits the central claim:

- **Capability ladder.** `quantitative performance -> robustness to data properties -> stronger
  or tuned competitors -> diagnostic analysis -> transfer or broader ability`. Each rung must
  license a stronger inference; another dataset or benchmark at the same level is not a new rung.
- **Core capability and its validation envelope.** `establish the capability -> test it in the
  decisive settings -> test failure, bias or safety conditions -> rule out the central
  alternative -> state the limits`. These checks belong to the main story; do not present each
  as a separate discovery.
- **Discovery loop.** `hypothesis -> decisive test -> what the evidence changed -> refined
  hypothesis -> next test`. Keep only the iterations that changed the claim; Results is not a
  lab notebook.

Keep the shortest chain that carries the central claim, usually
`establish -> stress-test -> rule out alternatives -> broaden -> bound`. Not every paper needs
every move.

## Do Not Repeat an Inference

A later subsection may reuse an earlier baseline or control, but it must add a deeper
discriminator, for example:

- association versus necessity;
- nominal performance versus robustness;
- an apparent gain versus a data, compute or tuning confound;
- one setting versus the edge of generalisation.

If two adjacent subsections both reduce to "X helps", merge them or move the weaker one to the
appendix.

## When the Claim Is About Why

Performance with and without a component shows that the component matters, not why. When the
claim is about mechanism, design the experiment that could break it: perturb, shuffle, mask,
misalign or remove the proposed signal, and check that the predicted degradation appears.

`association -> targeted disruption -> predicted degradation -> mechanism claim bounded to the tested design`

A mechanism enters the text only when such a measurement separates it from the nearest rival
explanation; with a claims licence, only when the licence grades it `measured`. Otherwise report
the effect and leave the mechanism out (see "Interpretation Inside Results").

## Close Each Evidence Unit With What It Establishes

After a group of measurements, say what they establish, no more broadly than the conditions
tested. Report failures, reversals, odd scaling, weak subgroups and trade-offs when they decide
where the claim holds or fails; never move a conclusion-changing boundary to the appendix.

## Main Text or Appendix

Before drafting Results, classify each result by what it does for this paper:

| Class | Test | Default place |
|---|---|---|
| Core | It advances the central claim | Main text |
| Necessary support | The reader must see it to accept the core result | Main text, briefly |
| Qualification | It bounds or changes the central interpretation | Main text if it changes it; otherwise appendix |
| Robustness | Same conclusion under another seed, estimator, threshold or setting | Appendix, with a pointer |
| Heterogeneity | Variation across groups, tasks or models | Main text if it is part of the claim; otherwise appendix |
| Provenance detail | Preprocessing, implementation, audit trail | Appendix, repository or reproducibility package |
| Edge case | A failure boundary | Main text if it changes how the claim reads; otherwise appendix |

Classify by function, not by name: in an analysis paper an ablation can be the core result.
Compression is for page limits, never for hiding inconvenient evidence.

## Interpretation Inside Results

Results may interpret a result locally only when the interpretation answers the question the
result just raised, the evidence for it sits in the same subsection, and the alternatives are
named. A measured mechanism may be stated at its licensed strength. A mechanism nobody measured
(graded `M: asserted`, or with no measurement behind it) is deleted, not softened: no "likely
because", "probably owing to" or "we speculate that". Broader synthesis belongs in the
Discussion (`conclusion.md`).

## Experiment Planning

```mermaid
flowchart TB
    A["Key Paper Claims"] --> B["What Contributions Are Claimed?"]
    B --> C1["Contribution 1"]
    B --> C2["Contribution 2"]
    B --> C3["Contribution 3"]
    C1 --> D1["Validation Experiment 1"]
    C2 --> D2["Validation Experiment 2"]
    C3 --> D3["Validation Experiment 3"]

    E["Method Pipeline Figure"] --> F["What Modules and Parameters Matter?"]
    F --> G1["Technical Module 1"]
    F --> G2["Technical Module 2"]
    F --> G3["Key Parameter 1"]
    F --> G4["Key Parameter 2"]
    G1 --> H1["Ablation Study 1"]
    G2 --> H2["Ablation Study 2"]
    G3 --> H3["Ablation Study 3"]
    G4 --> H4["Ablation Study 4"]
```

## Experiment Section Decomposition

```mermaid
flowchart TB
    S1["Experimental Setup"] --> S2["Validation Experiment 1"]
    S2 --> S3["Validation Experiment 2"]
    S3 --> S4["Ablation Studies"]
```

## Figure/Table Writing Rules

`Good tables are part of experiment communication quality, not decoration.`

1. Figure captions and table captions are equally important in the writing quality of Experiments.

### Hard rules

1. Put caption above the table.
2. Avoid vertical lines (`|`) in tabular columns.
3. Do not use double rules or dense `\hline` stacks.
4. Use `booktabs` style (`\toprule`, `\midrule`, `\bottomrule`) for clean structure.
5. Use as few horizontal rules as possible; lines should separate groups, not every row.
6. Highlight key numbers (best/second-best or target rows) with subtle color emphasis.

### Readability rules from review practice

1. Label metric direction in column headers (for example `PSNR ↑`, `LPIPS ↓`).
2. Add units when needed so values are interpretable without guessing.
3. Align text columns left; keep numeric columns consistently aligned.
4. Keep numeric precision consistent (same decimal places within a metric column).
5. Group multi-dataset or multi-setting results using `\multicolumn` + `\cmidrule`, not vertical separators.
6. One table, one message: do not mix unrelated results in a single table.
7. If rows represent different attributes/ablations, encode that explicitly in row names or attribute columns.
8. Keep caption focused on setting/protocol/notation, not long discussion.
9. If there is little detail to explain, use one concise sentence to summarize the main result.
10. For single-column figures/tables in two-column papers, prefer placing them in the right column when layout allows, so readers can enter the page from the left-top text without breaking reading flow.

### Minimal LaTeX checklist

1. Add packages in preamble: `\usepackage{booktabs}`, `\usepackage{colortbl,xcolor}` (and optionally `\usepackage{siunitx}` for decimal alignment).
2. Replace `\hline`-heavy style with `\toprule/\midrule/\bottomrule`.
3. Put `\caption{...}` before `\label{...}` and keep caption above.
4. Use restrained highlighting; never color too many cells.

## Recommended Ablation Package

1. One core ablation table for all major contributions.
2. Several focused mini-ablations for module-level design choices.
3. Matching qualitative visual results for each important ablation.

## Experimental Rigor Checklist

1. Are baselines recent and relevant?
2. Are metrics sufficient and standard for this task?
3. Is ablation tied to every key design claim?
4. Are claims in Abstract/Introduction supported by reported numbers?
5. Are limitations of evaluation scope explicitly stated?
6. Does each Results subsection establish a claim the previous ones did not?
7. Does every stated mechanism rest on a disruption experiment (licensed `measured` where there is a licence)?
8. Is any conclusion-changing result sitting in the appendix?

Sources: the sections from "Order Results as an Evidence Chain" to "Interpretation Inside
Results" are adapted from nature-skills (github.com/Yuan1z0825/nature-skills),
`skills/nature-shared/core/nature-results-discussion.md` and `main-text-discipline.md`,
Apache-2.0. Modified here: journal-specific framing removed, and the local-interpretation rule
rewritten so that an unmeasured mechanism is deleted rather than hedged.
