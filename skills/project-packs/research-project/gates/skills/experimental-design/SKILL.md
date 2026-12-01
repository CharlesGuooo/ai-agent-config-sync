---
name: experimental-design
description: >-
  Designs an ML experiment before it runs, so its result can resolve the preregistered kill
  threshold: the unit of analysis and pairing, how many seeds, baselines matched on training and
  inference compute, contamination checks, dev/test/final splits, the statistical test and what
  "±" means, and the protocol for LLM judges, human raters or real-robot trials. Use after
  falsification-design sets the threshold, or for "要跑几个 seed", "实验怎么设计", "这个对比公平吗",
  "测试集会不会被污染", "how many seeds do I need", "is this comparison fair", "is the benchmark
  contaminated", "how should I evaluate this". Distinct from falsification-design, which sets the
  threshold and freezes the design, and from ablation-planning, which chooses, costs and orders
  the ablations.
allowed-tools: Read, Write, Edit, Bash, Grep, Glob, AskUserQuestion
compatibility: "offline — one stdlib Python script for sweep and screening designs; no network, no credentials"
license: MIT
metadata:
  category: research
  tags: [experiment-design, seeds, statistics, contamination, evaluation]
  source: >-
    Forked from github.com/K-Dense-AI/scientific-agent-skills skills/experimental-design (MIT,
    K-Dense Inc.) and rewritten for ML experiments; no longer synced with upstream. Adapted text,
    all MIT: the sizing guidance in §2 (smallest effect of interest, sensitivity, the three-step
    simulation, post-hoc power) from K-Dense skills/statistical-power; the two sentences on a
    reused held-out set in §5 from K-Dense skills/arbor; the split roles in §5 and the
    cached-completion sentence in §1 from K-Dense skills/hypogenic; the first three checks in §8
    from Orchestra-Research/AI-Research-SKILLs 0-autoresearch-skill. references/classical-doe.md
    condenses the forked K-Dense references; scripts/doe_designs.py keeps two of its helpers,
    rewritten on the standard library.
---

# Experimental design for ML

One question, answered before any compute is spent: **can this experiment's result land on either
side of the kill threshold, and be believed when it does?** A design that cannot resolve the
threshold wastes the budget twice: once on the runs, and again on the argument about what they meant.

State handling and asking: [../idea-triage/references/state-contract.md](../idea-triage/references/state-contract.md).

## Where this sits: F → E → F

1. `falsification-design` steps 1–3 state the claim, draft the estimator and set the kill threshold.
2. **This skill** sizes seeds, splits and statistics so the threshold can be resolved, and writes a
   `## Design` section into the draft `PREREGISTER-<claim>.md`.
3. `falsification-design` resumes at step 4 and freezes the preregistration, design included, at
   step 7.

No threshold yet? Run falsification-design steps 1–3 first: every section below is sized against
it. Outside that funnel, ask for the smallest effect that would change the decision, in the
metric's units, and write the design to a file the user names.

| Not this skill | Goes to |
|---|---|
| The kill threshold, the excuse list, the split lock, the freeze | `falsification-design` |
| Which ablations to run, their cost and order; training-budget parity (kinds 3 and 4) | `ablation-planning` |
| What the finished numbers license you to say | `claim-calibration` |

## 1. Unit of analysis and pairing

The unit is what the claim generalises over, and the only thing an interval may count.

- **Training claim** ("method M trains better models"): the unit is the independent training run,
  one per seed.
- **Inference claim** ("prompting strategy P answers more items with a fixed model"): the unit is
  the evaluation item: a question, prompt, task instance or initial condition.

Measurements below the unit are not units: tokens within a sequence; episodes rolled out from one
trained policy when the claim is about training; prompts generated from one template; questions
sharing one passage, image or video; frames of one clip. Aggregate each to its unit before any
interval, or resample at the unit level (§6). Rerunning an evaluation that replays cached
completions checks reproducibility; it draws nothing new from the model, so its count is never a
sample size.

**Pair by default.** Every arm usually sees the same items, so compare per-item differences rather
than two independent means: pairing removes item difficulty, usually the largest variance source on
a benchmark. For training claims, give every arm the same list of seeds and pair on the seed index.
Where the method changes the architecture and initialisation cannot be shared, the data order and
evaluation seeds still can.

**Block what drifts.** GPU type; driver, CUDA, cuDNN and library versions; the evaluation-harness
version; the date, for any closed API model. Run every arm under the same block, or spread arms
evenly across blocks and record each run's block. Classical blocking, split-plot structure
(fine-tunes nested inside pretraining runs) and Latin squares are in
[references/classical-doe.md](references/classical-doe.md).

**Done when:** each claim names its unit and its count, every finer measurement is mapped to the
unit it aggregates into, and the pairing (items, seeds, or both) is stated.

## 2. Variance sources and seed count

Write down what one seed controls, because "the same seed" means different things in different
codebases:

- initialisation;
- data order and augmentation;
- evaluation sampling: decoding temperature, sampled episodes, environment seeds;
- nondeterministic kernels: atomic reductions, some attention and convolution backward passes, and
  the order of collective communication make two runs of one seed differ unless deterministic
  algorithms are forced. Measure the spread with kernels as they will run.

Where the framework allows, give initialisation, data order and evaluation separate seeds, so a
pilot can say which source dominates.

**The smallest effect of interest is the kill threshold** in the draft preregistration, in the
metric's units. It is the effect at which the author has said the claim dies, so the design must be
able to tell an effect of that size from zero. Use it as written. A convention such as "a medium
effect" stands in only when no threshold exists, and the design then says so.

**Size the seeds from a measured spread**: the SD of the per-seed paired difference between arms.
Sources, best first:

1. a pilot of the planned configuration, at least 5 seeds. A pilot is a run: it spends from the
   committed budget, and if the project keeps run records it gets one before launch. Its seeds
   count toward the final n only if the design said so before they ran, and only their SD was used;
2. the seed spread reported for the baseline you reproduce;
3. earlier runs of the same codebase.

A spread measured on one arm becomes √2 times that SD for the difference; this assumes pairing
gains nothing.

A pilot SD is itself uncertain: from 3 seeds, its 95% interval runs from 0.52 to 6.3 times the
observed value; from 5 seeds, from 0.60 to 2.9. Size on a range, not the point.

For n seeds the table gives two multiples of that SD: the half-width of the 95% t-interval, and the
smallest effect a two-sided paired t-test at alpha = 0.05 detects with 80% power.

| Seeds | 95% CI half-width (× SD) | Smallest effect with 80% power (× SD) |
|---|---|---|
| 3 | 2.48 | 3.26 |
| 4 | 1.59 | 2.13 |
| 5 | 1.24 | 1.68 |
| 6 | 1.05 | 1.43 |
| 8 | 0.84 | 1.16 |
| 10 | 0.72 | 1.00 |
| 15 | 0.55 | 0.78 |
| 20 | 0.47 | 0.66 |

Choose the smallest n whose detectable effect is at or below the threshold, and report the
**sensitivity**: n at half, one and two times the pilot SD. That table is the deliverable, not one
number. *Example:* threshold 1.0 point, pilot SD 0.5 → 5 seeds (detects 0.84); at SD 1.0 it takes
10. For other n or alpha, power is P(|T| > t*), where t* is the two-sided critical value of the central
t with n − 1 degrees of freedom and T is noncentral t with the same degrees of freedom and
noncentrality (effect/SD)·√n: `scipy.stats.nct`, or the simulation below.

When items are the unit, size items the same way. For accuracy on paired items, the SD of the
per-item difference is about √(share of items the arms disagree on). On 500 items with 20%
disagreement, the 95% half-width is ±3.9 points, and resolving a 2-point threshold takes about 3,900
items. A benchmark too small for the threshold is a finding to take back to falsification-design.

For designs no table covers (seeds and items both random, clustered items, a stopping rule),
simulate: (1) generate data from the assumed truth, the threshold effect plus the pilot's variance
components; (2) analyse it with exactly the planned test; (3) repeat at least 1,000 times. Power is
the share of rejections. Run it once more with the effect at zero: the rejection rate should be near
alpha, or the planned test is miscalibrated.

**Power is a planning number.** After the run, report the interval around the observed effect.
"Observed power" computed from that same effect restates the p-value and adds nothing.

**When the sized n exceeds the committed budget**, stop and put the choice to the human: a larger
budget, a coarser threshold (a dated falsification-design amendment), a narrower claim where the
variance is lower, or a lower-variance design (pairing, more items). Seeds cut quietly to fit the
budget give a threshold that fires on noise.

**Done when:** the seed (or item) count is written with the SD it was sized on, the source of that
SD and the sensitivity table, and its cost fits the committed budget or the human has been asked.

## 3. Baselines and parity

Training-budget parity (FLOPs, parameters, steps, sweep budget) is ablation-planning's kinds 3 and
4: plan it there. This section covers what those kinds leave out.

- **Recency.** Each baseline is the strongest method a reviewer in the subarea would name today, on
  the current model generation. For a method paper, the newest or larger base model with no method
  is a baseline too. Reproduce a baseline's published number before comparing against it, and
  report both.
- **Inference-time compute.** For reasoning, sampling and agent methods, match what is spent at test
  time: the number of samples (best-of-N against N majority-voted samples), generated tokens, tool
  calls or environment steps, wall-clock. Where it is cheap, report both arms as curves over that
  budget rather than single points. A gain that disappears at matched inference compute is a
  compute result.
- **Prompts and decoding.** The same template family, few-shot examples, chat template and decoding
  settings for every arm, and as much prompt-tuning effort for the baseline as for yours.
- **One harness.** Every number in a comparison comes from the same evaluation code and version. A
  number copied from another paper's table is marked as reported and kept out of the test.

**Done when:** every baseline names its version and source and its reproduced and published
numbers, and the inference budget of each arm is written down.

## 4. Contamination and leakage

Check each benchmark before it carries a claim, and write down what each check found.

- **Pretraining contamination.** Compare the benchmark's release date, and the date its items first
  appeared online (often earlier), with the model's documented training cutoff. Items public before
  the cutoff may be in the pretraining data.
- **Variants.** Evaluate a time-split variant (items created after the cutoff) or a perturbed one
  (rephrased questions, changed numbers, reordered options) beside the original. A drop on the
  variant is evidence of memorisation; report it with the main number.
- **Canaries.** If the benchmark ships a canary string, prompt the model with its prefix: a model
  that completes it has seen the benchmark files. Keep the canary in any data you release.
- **Open corpora.** When the training corpus is public, search it for the test items by exact
  substring or n-gram overlap.
- **Your own training data.** Deduplicate fine-tuning and synthetic data against every evaluation
  split, exact and near-duplicate. Data generated by a model that saw the test set counts.
- **Groups stay in one split.** Frames of one video, one scene, one user, one robot episode, one
  source document.
- **Preprocessing** is fitted on training data only: normalisation statistics, vocabularies,
  tokenizers.

Where a check is impossible, such as a closed model with no stated cutoff, the paper says so and the
design records the gap.

**Done when:** each benchmark records its release date against the model cutoff, the variant used,
the canary result where one exists, and the deduplication result.

## 5. Splits: dev, test, final

Keep each split's role fixed from the start: train for fitting and iteration, dev for choosing
methods, checkpoints, prompts and thresholds, test untouched until the final evaluation.
Out-of-distribution data is named as its own split and never silently substituted for a missing or
disappointing one.

A dev set consulted hundreds of times is fitted by the decisions made on it, even when no file
leaks: isolated worktrees prevent file contamination, not statistical leakage. Keep a final set that
no decision has touched for the claim, or disclose that the reported result was selected with
repeated feedback from the set it is reported on.

- Fix before the search how many dev repetitions, and what margin, count as an improvement. A rule
  of "the dev number went up" accepts noise.
- A benchmark that ships only a test set gets a dev split carved from training data or from a
  disjoint slice. The design says which, and the reported number excludes that slice.
- If the test split will be opened more than once (several preregistered decisions, later phases,
  rebuttal runs), hold back a final split as well, opened once, for the paper's headline.
- falsification-design step 6 locks these splits by path and stamps the repository. This section
  names them.

**Done when:** every split has a role, a path and a count, and the number of times test and final
will be opened is written down.

## 6. Statistics

- **Paired tests over shared items:** a paired bootstrap over items (resample items, recompute the
  difference), a sign-flip permutation test, or McNemar's exact test for correct/incorrect
  outcomes. Over seeds: the paired t-interval on per-seed differences.
- **Clusters.** When items come in groups (questions per passage, prompts per template, episodes
  per environment instance), resample groups rather than items, or use cluster-robust standard
  errors.
- **Two levels.** A training claim meant to hold beyond these particular items needs item variance
  in its interval too: resample seeds, then items within each seed, or fit seed and item as random
  effects.
- **Say what "±" means**, every time: the SD across seeds (spread), the standard error (precision of
  the mean) or the 95% CI half-width, with n and the unit. An SD across seeds is not a confidence
  interval.
- **Few seeds, honest intervals.** At 3 seeds the t quantile is 4.30, not 1.96. A percentile
  bootstrap over 3–5 seeds behaves like a z-interval with a shrunken SD and comes out far too
  narrow; use the t-interval, or show every seed.
- **Multiplicity.** Name the primary comparison: the one the kill threshold is on. Everything else
  is secondary; adjust it (Holm, or Benjamini–Hochberg when there are many) or label it
  exploratory. "Wins on 7 of 10 benchmarks" needs a pre-declared aggregate or a sign test.
- **RL across many tasks.** Report the interquartile mean with stratified bootstrap intervals
  (resample runs within each task) and performance profiles, rather than a mean of per-task means.

**Done when:** the primary test, its interval, the resampling unit, the meaning of "±" and the
multiplicity rule are written into the design.

## 7. Evaluation design

**LLM as judge.**

- Position: judge both orders and count a win only when the two verdicts agree, or balance positions
  across items.
- Length: report response lengths, and use a length-controlled comparison.
- Self-preference: the judge comes from a different model family than every contestant, or a second
  judge from another family confirms the result.
- Calibration: humans blind to the system label a random sample, stratified by the judge's verdict.
  Report the judge's agreement with them; a difference smaller than the judge's disagreement rate
  shows nothing.
- Pinning: the exact model version, the judge prompt (hashed), decoding settings and call dates.
  Closed APIs change under one name, and temperature 0 does not guarantee determinism there: rerun
  a subset to measure the judge's self-consistency.
- Prompt format and answer extraction are variance sources: fix and report them, or vary them in a
  small sensitivity check.
- Cost: a local open-weights judge is the default. An API judge is a paid run, inside the committed
  budget like any other.

**Human evaluation of generative models** (text, image, video, audio, 3D).

- Raters: who they are, how many per item (at least 3, to measure agreement), and the qualification
  and attention checks. Report inter-rater agreement (Krippendorff's alpha or Fleiss' kappa).
- Blinding: strip names, watermarks and file metadata; randomise each system's side and position per
  trial; show every system the same items.
- Sample size: a two-way preference needs about 200 independent judgments to detect 60:40, and
  about 780 for 55:45 (alpha = 0.05, 80% power). Judgments by one rater or on one item are correlated,
  so bootstrap over items.
- Ethics: the venue may require review for work with human raters; hypothesis-generation's human
  participants section covers the protocol.

**Real-robot trials.**

- Counts: 7 successes in 10 trials has a 95% interval of 40–89%. Size trials like items in §2.
- Initial conditions: generate the set (object poses, positions, lighting, distractors) from a
  seeded procedure before the evaluation, and give every policy the same set. Analyse per
  condition, paired.
- Order: interleave policies through a session (A B B A …), because scene wear, lighting and
  battery drift over time.
- Blinding: a script picks the policy and logs it; the operator who resets scenes and judges success
  does not know which policy is running. The success criterion, time limit and intervention rule are
  written before the first trial.
- Sim and real: separate protocols and separate reports, never pooled. How a hardware fault is
  scored goes into the excuse list (falsification-design step 5).

**Scale.** Check the conclusion at 2–3 scales of model, data or compute, an order of magnitude apart
where the budget allows. A gain that shrinks with scale is a result to report. If one scale is all
the budget allows, the claim is scoped to that scale (claim-calibration).

**Done when:** every evaluation the design uses has its protocol written (the judge's version and
calibration; the raters and their blinding; the robot's trial count, condition set and success
criterion), and the scales are named.

## 8. Sanity checks before trusting a number

Before any comparison is read:

- Did training converge? No NaN or Inf in the loss or the metrics?
- Does the baseline reproduce its expected performance?
- Is the data loading correct? Spot-check a few samples.

Then, for the evaluation: the split and item count are the intended ones; the metric matches the
official scorer on a few hand-checked examples; the checkpoint evaluated is the one recorded;
generations are not silently truncated, and answer-extraction failures are counted.

**Done when:** the design lists these checks with the baseline number its reproduction must hit and
the tolerance, and each run's notes tick them before its number enters a comparison.

## The artifact

A `## Design` section in the draft `PREREGISTER-<claim>.md`, written before falsification-design
freezes it. Sweep and screening matrices from `scripts/doe_designs.py` go to CSV files the section
names.

```markdown
## Design  (experimental-design)
Unit: training run · 5 seeds (0–4), the same list for both arms, paired on seed index
One seed controls: init + data order · evaluation greedy · kernels as in production
Sizing: kill threshold 1.0 pt of F1 gain · SD of the per-seed gain 0.5 (pilot, 5 seeds)
        → 5 seeds detect 0.84 pt at 80% power · sensitivity: SD 0.25 → 3 · 0.5 → 5 · 1.0 → 10
Cost: 2 arms × 5 seeds × (0.5 GPU-h at 125M + 5.5 at 1.3B) = 60 of 200 GPU-h committed
Baselines: B1 (code @ 4e1c2d0), published 61.2, reproduced 60.9 · training parity → ABLATIONS A3, A4
           · inference: greedy, 1 sample, 512 new tokens, both arms
Contamination: benchmark released after the backbone's cutoff · no canary shipped
               · fine-tuning data vs val: 0 exact, 3 near duplicates → removed
Splits: train → iterate · val minus val_rare → select · val_rare (412 sequences) → test, opened once
        · final: none
Statistics: primary = paired 95% t-interval on the per-seed F1 gain at 1.3B · other subsets Holm-adjusted
            · "±" = 95% CI half-width over 5 seeds
Evaluation: no judge, raters or robot · scales: 125M and 1.3B on the same seeds
Sanity: §8 checks; the baseline must land within 0.5 of 61.2
```

## What makes this non-obvious

Asked to design an experiment, a competent agent picks three seeds by habit, reports "mean ± std"
without saying what the ± is, and compares against numbers copied from papers. The value here is in
four moves it does not make unprompted: sizing the seeds against the kill threshold (§2), checking
contamination before a benchmark is used rather than after a reviewer asks (§4), matching inference
compute (§3), and counting how often the dev set has been consulted (§5).

## Standalone behaviour

| | |
|---|---|
| **Wants** | The draft `PREREGISTER-<claim>.md` (claim, estimator, kill threshold), the committed budget, `ABLATIONS.md` if it exists |
| **Fallback** | Ask for the smallest effect that matters and the budget in one question; write the design to a file the user names |
| **Degrades without an environment** | With no pilot, sizing rests on a published or earlier seed spread and says so; with no run records, the pilot is noted in the design itself |
| **Does not degrade** | The unit, the sizing table, the contamination checks, the split roles, the statistics and the sanity checks |

## Key references

- Bouthillier et al. (2021). Accounting for variance in machine learning benchmarks. arXiv:2103.03098
- Miller (2024). Adding error bars to evals: a statistical approach to language model evaluations. arXiv:2411.00640
- Agarwal et al. (2021). Deep reinforcement learning at the edge of the statistical precipice. arXiv:2108.13264
- Dwork et al. (2015). The reusable holdout: preserving validity in adaptive data analysis. *Science* 349(6248):636–638. doi:10.1126/science.aaa9375
- Zheng et al. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. arXiv:2306.05685
- Dubois et al. (2024). Length-controlled AlpacaEval: a simple way to debias automatic evaluators. arXiv:2404.04475
- Panickssery, Bowman & Feng (2024). LLM evaluators recognize and favor their own generations. arXiv:2404.13076
- Zhang et al. (2024). A careful examination of large language model performance on grade school arithmetic. arXiv:2405.00332
- Jain et al. (2024). LiveCodeBench: holistic and contamination free evaluation of large language models for code. arXiv:2403.07974
- Srivastava et al. (2022). Beyond the imitation game (BIG-bench; its canary string). arXiv:2206.04615
