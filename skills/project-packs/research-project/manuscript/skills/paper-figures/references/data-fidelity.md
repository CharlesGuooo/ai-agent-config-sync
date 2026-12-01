# Data fidelity: what a figure may and may not do with the numbers

Rules 1–7 are adapted from §1 ("Data fidelity & self-consistency") of `figure-style` in
github.com/HughYau/AcademicForge, `skills/claude-science/figure-style` (Apache-2.0); changes: ML
examples, and the cross-references to that collection's `paper-narrative` and `figure-composer`
skills removed. Rules 8–9 are this skill's own. All nine apply to every plot, in every venue.

1. **Excluded rows stay out of summaries.** A row the source data marks as excluded or flagged is
   either left out or drawn with a visibly different marker (open, hatched) and named in the key.
   It never enters a mean, median or error bar drawn beside the included rows.
2. **Only comparable arms are visual peers.** Arms measured under different conditions (a different
   number of seeds, training budget, initialisation, prompt or evaluation protocol) are not drawn
   as equals. Separate them with a facet break or a mark on the label, and state the difference
   once in the caption.
3. **Self-consistency.** Every key, threshold and title inside the figure must hold for every
   plotted row. Before saving, check each categorical label against the rule that defines it; if a
   row contradicts its label or the title, the figure is wrong, not the data.
4. **A sentence title must be true of every category.** Test a claim-title ("Ours wins at every
   scale") against every row on the axis. If any contradicts it, qualify it ("at 3 of 4 scales")
   or turn it into a description.
5. **State n and what was held fixed.** Every panel with a summary mark states `n` and the unit it
   counts (seeds, evaluation items, episodes), and every small multiple that holds a variable fixed
   states its value, in the panel or in the caption.
6. **Reference structure is reference.** An ordering, grouping or taxonomy drawn as context comes
   from an established source, not from clustering the plotted results, unless that structure is
   itself the result.
7. **One number per claim.** A quantitative claim (accuracy, speed-up, cost) has exactly one value
   across every panel, caption, table and the abstract. Define what it measures and use that value
   everywhere.
8. **Plot only from data files you can name.** Every plotted value is read by the plotting script
   from a results file that the caption or the figure's provenance record can point to (a
   `results/…/metrics.json`, an evaluation log, a CSV the run wrote). Never type a number into a
   plotting script from memory, from a draft, or from a table in the paper. If the project keeps
   run records, the file should be one a recorded run produced; record the source path in the
   export manifest (`figure_export.py` writes one with `provenance={"raw_data": ...}`).
9. **Disclose how qualitative samples were selected.** For any grid of generated images, videos,
   3D assets, rollouts, attention maps or model outputs, state in the caption or appendix:
   - **random or curated**: drawn at random (from which pool, with which random seed) or picked
     by hand (by what criterion: best, typical, failure);
   - **which seeds or checkpoints** produced the samples, and the prompts or inputs used;
   - **what else was tried**: if curated, how many candidates were looked at, and where a random
     sample or the failure cases appear.

   A curated sample shown as typical is a misleading figure. When the paper claims typical
   behaviour, show a random draw, or curated samples next to a random one.
