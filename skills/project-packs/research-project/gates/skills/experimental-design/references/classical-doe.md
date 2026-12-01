# Classical design of experiments, for ML

What transfers from the classical design literature, with ML examples. SKILL.md points here from
§1, §2 and §5; where the two differ, SKILL.md wins.

## Contents

- [The experimental unit and pseudoreplication](#the-experimental-unit-and-pseudoreplication)
- [Nested and split-plot structure](#nested-and-split-plot-structure)
- [Blocking](#blocking)
- [Randomisation](#randomisation)
- [Latin squares and balanced orders](#latin-squares-and-balanced-orders)
- [Factorial designs](#factorial-designs)
- [Fractional factorials, resolution and aliasing](#fractional-factorials-resolution-and-aliasing)
- [Space-filling designs for sweeps](#space-filling-designs-for-sweeps)
- [Sequential designs and early stopping](#sequential-designs-and-early-stopping)
- [Key references](#key-references)

## The experimental unit and pseudoreplication

The experimental unit is the smallest thing an arm is independently applied to. Replication counts
units. Measurements below the unit describe it more precisely, but they are not replicates; counting
them as replicates is **pseudoreplication**, which shrinks the interval without adding evidence. No
analysis recovers replication that was never run.

| Claim about | Unit | Measured below the unit |
|---|---|---|
| a training method | the training run (seed) | evaluation items, tokens, checkpoints of one run |
| a prompting or decoding method on a fixed model | the evaluation item | samples drawn for one item; reruns of cached completions |
| a policy-learning method | the trained policy (seed) | episodes rolled out from one policy |
| a data pipeline | the model trained on one draw of the pipeline | items within that draw |

Two fixes: average to the unit before computing the interval, or model the nesting by resampling
units (cluster bootstrap) or fitting the unit as a random effect.

## Nested and split-plot structure

When one factor is expensive to change and another is cheap, the cheap one is applied inside units
of the expensive one. That is a split-plot. In ML: the pretraining recipe is the whole plot
(expensive) and the fine-tuning recipe the subplot (cheap).

- Each pretraining run is the unit for the pretraining factor. The fine-tunes inside it are
  replicates for the fine-tuning factor only.
- One pretraining run per arm with five fine-tuning seeds each is n = 1 for the pretraining
  comparison, however narrow its interval looks.
- There are two error terms. The pretraining factor is tested against run-to-run variation between
  pretraining runs; the fine-tuning factor against variation between fine-tunes within a run.

The same shape recurs: architecture × inference-time setting; dataset version × training seed;
robot hardware unit × policy.

## Blocking

A block is a set of runs expected to be alike on a nuisance factor. Run every arm inside each block
and the block's effect cancels out of the comparison. Leave a nuisance factor aligned with one arm
and it is confounded with the effect.

Nuisance factors worth blocking on in ML:

- GPU type and node; driver, CUDA, cuDNN, framework and kernel-library versions;
- evaluation-harness, tokenizer and chat-template versions;
- the date, for closed API models that change under one name;
- for robots: the hardware unit, session, operator and time of day (lighting);
- for human evaluation: the rater and the session.

Block what you can, randomise what you cannot, and record each run's block as a column beside it.
Analyse with the block in the model (arm + block), or as a paired difference within each block.

## Randomisation

Randomisation spreads the nuisance factors nobody named evenly over the arms, in expectation. In
ML it matters wherever an order or an assignment could line up with drift:

- the order arms are queued on a shared cluster over several days: interleave them, so a driver
  update or a failing node does not land on one arm;
- presentation order and side in human evaluation;
- the order policies run in during a robot session, and when each initial condition comes up;
- the assignment of seeds to arms, when seeds are not shared.

Use a seeded procedure, and record the seed with the software versions.

## Latin squares and balanced orders

A Latin square removes two nuisance factors at once: each arm appears exactly once in every row and
every column. In human evaluation, rows are raters and columns are positions in the session, so
every rater sees every system and every system appears once in every position. A Williams design
also balances which system immediately precedes which, against carry-over such as anchoring and
fatigue.

## Factorial designs

Changing one factor at a time cannot see interactions, and training recipes are full of them: a
learning rate that is right with warmup can be wrong without it. A full 2^k factorial runs every
on/off combination of k components and estimates every main effect and interaction.
ablation-planning's kind 6 (neither, A, B, A+B) is the 2^2 case.

- In ±1 coding, the effect of A is the mean of the runs with A on minus the mean with A off. The
  AB interaction is the mean where A and B agree minus the mean where they differ. A regression
  coefficient in the same coding is half the effect; say which one you report.
- Each cell is a stochastic run. Replicate the cells with seeds, or every effect carries seed noise.
  Without replicates, an interval needs the high-order interactions assumed negligible and pooled
  as error, and the design must say so.

## Fractional factorials, resolution and aliasing

Screening k components in a full factorial gets expensive past four or five: 2^6 is 64 trainings.
A 2^(k−p) fraction runs 2^(k−p) of them and pays with **aliasing**: some effects share one column
and cannot be told apart.

`scripts/doe_designs.py` builds a fraction from a generator in Yates notation. Single letters are
the base factors, run as a full factorial; each longer word defines one more factor as the product
of its letters. Words map to factors in the order given.

```python
from doe_designs import fractional_factorial, write_csv

tricks = {"warmup": (False, True), "label_smoothing": (0.0, 0.1), "ema": (False, True),
          "grad_clip": (False, True), "qk_norm": (False, True), "z_loss": (False, True)}
design = fractional_factorial(tricks, "a b c d abc abd", seed=7)  # 6 factors in 16 runs
write_csv(design, "configs/screen-6f-16runs.csv")
```

**Reading the aliasing.** Name the factors A–F in order. Each generated factor contributes a word
to the defining relation: E = ABC gives I = ABCE, and F = ABD gives I = ABDF. Their product, with
letters that appear twice cancelled, gives I = CDEF. The **resolution** is the length of the
shortest word, here 4. An effect's aliases are its products with each word: AB is aliased with CE
(AB · ABCE) and with DF (AB · ABDF).

| Resolution | What is aliased | Use |
|---|---|---|
| III | main effects with two-factor interactions | screening only: a large main effect may be an interaction |
| IV | two-factor interactions with each other; main effects are clear of them | main effects, if three-factor interactions are negligible |
| V | main effects and two-factor interactions only with higher-order terms | both, if higher-order interactions are negligible |

- State the resolution and the aliases before reading any column. "Component C has no effect" is
  unsafe while C is aliased with an interaction that could cancel it.
- Screen, then confirm. Keep the few factors with large effects and test them again in a full
  factorial with seeds, or as ablations.
- To separate aliased pairs, run a second fraction with the generated words negated
  (`"a b c d -abc -abd"`). It doubles the runs; recompute the defining relation of the combined
  design before reading it.

## Space-filling designs for sweeps

A grid spends most of its runs repeating values of the dimensions that matter while it varies the
ones that do not. Random search avoids that waste (Bergstra & Bengio, 2012). A Latin hypercube also
guarantees even coverage of each dimension: every range is cut into n bins, and each bin is
sampled exactly once.

```python
from doe_designs import latin_hypercube, write_csv

sweep = latin_hypercube({"log10_lr": (-5, -3), "log10_wd": (-3, -1), "warmup_frac": (0.0, 0.1)},
                        16, seed=11)
write_csv(sweep, "configs/sweep-lhs16.csv")  # the launcher sets lr = 10 ** log10_lr
```

- Sample log-scale hyperparameters as exponents, as above. Round integer ones after sampling, or
  screen them as levels instead.
- Give conditional hyperparameters (momentum only for SGD) one design per branch.
- A sweep selects on dev, so its best dev score is biased upward by the selection itself. Re-run
  the selected configuration with fresh seeds before it counts, and give the baseline the same
  sweep budget (ablation-planning kind 4).
- Maximin compares every pair of points. Above a few hundred samples, pass `criterion=None`.

## Sequential designs and early stopping

Looking at accumulating results and stopping the first time an interval excludes zero inflates
false positives, because every look is another chance to cross by luck. A sequential design fixes
the looks in advance.

- **Group-sequential.** Declare the number of looks (after 5, 10 and 15 seeds, say) and a boundary
  for each. Pocock uses the same strict boundary at every look. O'Brien–Fleming is very strict
  early and close to the unadjusted level at the end. Alpha-spending (Lan–DeMets) fixes how much of
  alpha each look may use. The maximum n grows a little; the expected n usually falls.
- **Futility.** Stopping because the effect is clearly below the kill threshold cannot inflate false
  positives; it can only cost power. Write the futility rule into the design, so that stopping is
  not a choice made after looking.
- **ML mappings.**
  - Adding seeds in stages is group-sequential, under a rule fixed before the first stage.
  - Successive halving, Hyperband and ASHA stop weak configurations early. They are optimisation,
    not tests: the configuration they pick needs its own confirmatory runs on fresh seeds and the
    test split.
  - "Train until the dev metric stops improving" is selection on dev, and spends the dev budget
    (SKILL.md §5).
- **Check the rule by simulation.** Generate per-seed results with no effect, using the pilot SD,
  apply the stopping rule look by look, and count how often it declares a win. That rate must be at
  or below alpha. R's gsDesign and rpact compute standard boundaries; a custom rule is checked this way.

## Key references

- Montgomery, D. C. (2019). *Design and Analysis of Experiments* (10th ed.). Wiley.
- McKay, M. D., Beckman, R. J., & Conover, W. J. (1979). A comparison of three methods for selecting
  values of input variables in the analysis of output from a computer code. *Technometrics*,
  21(2), 239–245. doi:10.1080/00401706.1979.10489755
- Bergstra, J., & Bengio, Y. (2012). Random search for hyper-parameter optimization. *Journal of
  Machine Learning Research*, 13, 281–305.

Condensed and adapted in part from the references of K-Dense-AI/scientific-agent-skills
`skills/experimental-design` (MIT).
