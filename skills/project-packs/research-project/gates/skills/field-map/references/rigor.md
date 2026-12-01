# Rigor appraisal: where a paper's evidence stops

> Adapted from `skills/nature-paper-xray/references/evidence-boundary.md` in
> [Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills) (Apache-2.0; licence text
> in [LICENSE-Apache-2.0.txt](LICENSE-Apache-2.0.txt)). Changed here: retargeted to ML and AI
> papers, with pretraining contamination, inference-time compute and seed spread added; severity
> tied to the anomaly patterns in SKILL.md; the hand-off of acceptance and novelty judgements to
> another skill removed, since neither is made here.

The questions behind the four-item rigor appraisal in SKILL.md, Phase 2. Use them on the papers
whose claims feed an anomaly, not on every paper in the corpus. Each finding is a reading
observation with a pointer (`[Paper: …]`), never a verdict on the authors.

## Number agreement

- Do the text, tables and figures give the same value at the same precision?
- Is every number tied to the condition that produced it: dataset and split, model size, number of
  runs or seeds, decoding settings?
- Is spread reported (standard deviation, interval, number of seeds), or a bare mean? If the paper
  does not say what "±" means, record that.
- When a figure and a table disagree, record both values and where they are. Do not pick one.

## Baseline fairness

An improvement is only an improvement against a fairly treated baseline.

- Same training data, same step or token budget, same tuning effort?
- Did the authors re-run the baseline, or copy its number from a paper with a different setup
  (data, tokenizer, evaluation harness, prompt format)?
- Is the baseline's number from its best configuration or a default one? If its own paper needed a
  schedule or a trick, was that applied here?
- For inference-time methods: are samples, tokens, reasoning length or agent steps matched? Best-of-N
  against a single chain is not a like-for-like comparison.

An under-tuned baseline does not establish an improvement, and a missing budget statement is a gap,
not a pass.

## Selection pressure

- Were hyperparameters, checkpoints, prompts or decoding settings chosen on the test set, or with
  knowledge of it?
- Is the result the best of several runs or seeds, with the others unmentioned?
- Was the metric, or the benchmark subset, chosen after seeing which one favours the method?
- If a threshold or a stopping rule was tuned, on which data?

## Leakage and contamination

- Does any preprocessing see test data, directly or through fitted statistics such as normalisation
  constants, a vocabulary or cluster centres?
- Can train and test share near-duplicates: the same document, a re-uploaded image, the same scene
  or subject?
- For pretrained components, could the evaluation set have been in the pretraining corpus? Compare
  the benchmark's release date with the model's training cutoff, and look for a contamination check,
  a canary string, or results on a rephrased or post-cutoff variant.
- Is the split random where the question needs a split by group, by time or by environment?

## Cost and scope

- Compute, memory, latency, and the deployment the method assumes.
- Does the claim hold at the scale the paper ran, or only at the scale it implies? One model size is
  one point on a curve.
- Do the results support the stated limitations, or merely concede them?
- Which domains, languages, modalities or regimes does the evidence cover, and where does the
  conclusion stop applying?

## Reporting gaps

Keep the paper's own modality: "may" is not "does", "suggests" is not "shows", "some settings" is
not "all settings", and an unreported result is not evidence of no effect.

Where the paper does not report something its conclusion needs, write that it does not report it.
Do not fill the gap with a plausible number, an assumed default, or a value remembered from a
similar paper. Tag your own inference `[Analysis]` and keep it apart from what the paper states.

## Severity

Rank each finding against the paper's own claim:

- **Changes the conclusion**: the headline claim does not survive.
- **Weakens the conclusion**: the direction holds; the size or the generality does not.
- **Limits the scope**: true as stated, narrower than a reader would assume.
- **Presentation only**: the evidence is fine; the reporting is unclear.

A finding in the first two tiers makes the paper a candidate anomaly: pattern 4 when the claim
outruns its measurement, pattern 1 when another paper's number contradicts it. Severity ranks
findings, never papers, and the High / Moderate / Low rating in SKILL.md stays a reading of the four
items, not a score.
