# Nature / Science Summary Drafting Examples

**Reviewed: 2026-12-01.** These are illustrative, unexecuted writing scaffolds.
Bracketed content must be replaced by findings from the author's actual study.
They are not quotations, published abstracts, or evidence for a scientific claim.

Nature Articles use a referenced summary paragraph, ideally no more than 200
words, with few nonessential numbers or abbreviations. Nature Machine Intelligence,
Science, Science Robotics and other journals have different article-type rules;
verify them before adapting the text.

Source: https://www.nature.com/nature/for-authors/formatting-guide

## Example 1: A machine-learning capability

```text
[Task] matters for [specific application or scientific question], but current
models fail when [precise condition] [verified background citation]. Here we
show that [actual principal finding] on [benchmarks or settings actually
tested]. We combined [approach] with [controls or ablations that rule out the
main alternative explanation] to test whether the gain comes from [stated
cause] rather than [nearest rival such as scale or extra data]. The results
support [bounded interpretation]; [alternative or limitation] remains open.
These findings establish [specific advance] and motivate [next test, clearly
distinguished from a demonstrated application].
```

Name the evaluation conditions; do not let a benchmark result stand in for a
real-world deployment. Do not add a mechanism, a percentage or a broad impact
claim to make the summary sound concrete.

## Example 2: A robot-learning result

```text
[Capability] remains difficult for robots because [specific obstacle]
[verified citation]. We report [measured result] on [robot platform, task
set, number of trials and conditions], with [real-world or simulated] trials
reported separately. [Independent test, such as unseen objects or
environments] indicates [interpretation] within [stated uncertainty and scope].
The work establishes [what the evidence actually establishes], without yet
demonstrating [untested environments, embodiments or durations].
```

Report the number of trials and how initial conditions were varied. Simulation
success is not real-world success, and a laboratory demonstration is not a
deployment.

## Example 3: An analysis of what a model computes

```text
[Behaviour] in [model family] is widely used but poorly understood [verified
citation]. Using [interventions, such as ablation or activation patching] on
[models, layers and prompt distribution actually studied], we find that
[component or representation] is necessary for [behaviour] under [stated
conditions]. [Control intervention] rules out [nearest alternative]. The result
explains [bounded aspect] in the models tested; whether it holds for [other
models or scales] remains untested.
```

Separate what an intervention showed from what a probe or a feature label only
suggests. Do not generalise from the models examined to "language models".

## Adapting to another journal

Check required headings, word count, citation policy, and numerical detail at the
target venue. Count the final text; these placeholder examples do not demonstrate
that a completed abstract meets its limit. See `nature_science_style.md` under
`references/` for the source-grounded writing guidance.
