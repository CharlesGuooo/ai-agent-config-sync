# Systems Papers

For papers whose contribution is a system: training or serving infrastructure, inference
efficiency, schedulers, compilers and runtimes for ML (MLSys, and the systems venues that publish
ML systems). Venue facts (page limits, templates, artifact evaluation) are in `venue-templates`;
read the current call before planning pages.

## The Thesis Carries Its Own Boundary

Build the paper around one comparative sentence:

`X is better for applications Y running in environment Z.`

The introduction states it, the design explains how X achieves it, and the evaluation tests it.
Because Y and Z bound the claim, the formula fits a licensed one-sentence thesis: when the
project has an approved thesis, it is this sentence, and the evaluation tests exactly it.

## Blueprint

| Section | Job |
|---|---|
| Abstract | Five sentences: context, gap, thesis, approach and headline results, availability |
| Introduction | Problem with concrete numbers (only the author's measurements or cited ones), the gaps in existing systems, the key insight as the thesis, the contributions |
| Background and motivation | Terms the reader needs, defined before use; observations from real measurements, each leading to a design insight |
| Design | Architecture figure first, then one subsection per component: what it solves, the choice made, the alternatives considered and why they lost |
| Implementation | Language, size, what it builds on, non-obvious engineering decisions |
| Evaluation | Setup; end-to-end comparison; microbenchmarks and ablation; scalability |
| Related work | Grouped by approach, each group ending with how this system differs |
| Conclusion | Problem, solution, key result |

Contributions: as many as the claims licence supports, each mapped to the section that delivers
it. Nothing fixes the count.

## Four Patterns

1. **Gap to answer.** List the specific shortcomings of existing systems as G1..Gn, each with
   evidence; give each a design answer A1..An; test each Gi→Ai pair in the evaluation. Reviewers
   can check the contract line by line. Write each gap as a located observation: "the systems
   located within the documented search boundary assume X, which breaks when Y (evidence)". A
   gap stated as "no existing system provides W" is a claim about every system, which nobody can
   support; name the nearest system instead.
2. **Observation-driven.** Present measurements from real workloads or traces (O1..O3) in the
   motivation, derive a design insight from each, and build the components on those insights.
   Never fabricate an observation, a trace or a deployment.
3. **Contribution list.** Number the contributions, tag each (analysis, design, algorithm,
   system, evaluation) and point each to its section.
4. **Thesis formula.** The sentence above as the top-level structure; the other patterns fill in
   the detail.

## Design Sections Discuss Alternatives

For every major decision, say what was not chosen and why. A summary table helps when there are
several:

| Decision | Our choice | Alternative | Why not |
|---|---|---|---|

## Evaluation States Each Conclusion Three Times

1. As a hypothesis at the start of the subsection ("we expect X to beat Y on metric M under
   workload W, because of design choice D");
2. as the result at its end;
3. in the figure or table caption.

A "because" clause is a mechanism claim. Before the results it is a hypothesis and may stand as
one. In the result sentence and the caption, keep it only if an ablation or microbenchmark
isolates that design choice; where the project has a claims licence, only if the licence grades
the mechanism `measured`. Otherwise report the result and drop the "because".

The evaluation tests the thesis; it does not prove it. Three kinds of experiment:

- **End-to-end:** X against the strongest baselines, for Y, in Z.
- **Microbenchmarks and ablation:** remove or replace each design component to measure what it
  contributes.
- **Scalability:** behaviour as model size, cluster size or load grows.

Report the testbed, baselines with their versions and configurations, workloads and metrics in
enough detail to reproduce, and give the baselines the same tuning effort.

## Writing Habits

- Manage the reader's state: never use a concept before introducing it, and give a forward
  pointer when something is defined later.
- Put a figure on the first page that carries the core idea.
- Related work groups prior systems by approach and states the difference explicitly; a
  comparison table helps once four or more systems are compared on the same dimensions.
- Never copy paragraphs from exemplar papers; borrow structure only.

Sources: adapted from Orchestra-Research/AI-Research-SKILLs,
`20-ml-paper-writing/systems-paper-writing` (SKILL.md, `references/writing-patterns.md`,
`references/section-blueprints.md`), MIT, (c) 2025 Claude AI Research Skills Contributors.
Changed here: the venue tables and page budgets removed (venue facts live in `venue-templates`),
"evaluation proves it" replaced by "tests it", the "no existing system provides W" gap rewritten
as a located observation, "because" clauses bound to a measurement or the claims licence, and the
fixed contribution count removed.
