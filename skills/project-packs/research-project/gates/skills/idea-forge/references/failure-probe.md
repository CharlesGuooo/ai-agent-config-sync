# The failure probe

Run the current best model on the task, inference only, and hand `idea-forge` the places where it
fails. A literature map says what the field reports; a probe shows what the best system actually
gets wrong today, on examples anyone can open.

Adapted from Orchestra-Research/AI-Research-SKILLs, `21-research-ideation/brainstorming-research-ideas`
framework 6 "Failure Analysis and Boundary Probing" (MIT, (c) 2025 Claude AI Research Skills
Contributors): the boundary types and the self-check.

## Only on the human's allowance

A probe spends compute before selection, so it runs only when the topic's `state/decisions.jsonl`
holds a live `probe` decision (the research environment's `ONBOARDING.md` §4); `STATE.md` shows it on
its `PROBE` line. Without one, skip this file, and write "no failure probe ran" in the candidate
pool's header. Do not ask for an allowance here: the human was offered one when the topic opened.
Without the research environment, there is no `state.py` to hold the receipts, and no probe.

## Steps

1. **Pick the model.** The strongest model on this task that the field map names, by its reported
   number on the standard benchmark, with public weights or an API. Write down which paper or
   leaderboard says it is the strongest, and the version you ran.
2. **Pick the data.** The benchmark's standard evaluation split, or a fixed random sample of it
   with the seed recorded. Then, as far as the allowance stretches, slices that cross a boundary
   of that evaluation:
   - **distributional**: inputs from outside the benchmark's distribution;
   - **scale**: inputs at a tenth or ten times the usual size (length, resolution, scene size);
   - **adversarial**: inputs perturbed to break the model on purpose;
   - **compositional**: inputs that need two capabilities at once;
   - **temporal**: data from after the model's training cutoff.
3. **Inference only.** No gradient step and no fine-tuning: the probe measures the model as
   released. Hook rule 3 refuses training launchers before a selection, and a probe allowance never
   opens it.
4. **Record before spending.** Code goes in the topic's `code_root` repository; commit it, then
   `state.py append runs '{"ev":"run.started","id":"R01","probe":true,…}'` with the usual fields. A
   paid API is `"where":"cloud:<provider>"` and spends the probe's dollars. When `state.py` refuses
   because the allowance is spent, stop probing and write up what you have.
5. **Keep the per-example outputs.** Copy the small files the numbers come from (per-example
   predictions with their input IDs, and the metric) into `state/raw/runs/R01/`, then
   `state.py receipt R01 --status ok --gpu-hours … [--usd …]`.
6. **Group the failures by something a reader can check.** A failure mode is a property of the
   inputs or outputs that anyone can verify on the examples: "questions whose second hop needs a
   date", "hands under occlusion". It is never the model's own account of its error. Count each
   mode with a script over the receipted evidence, not by reading and estimating, and list three to
   five example IDs for it.
7. **Write `ideas/PROBE-<date>.md`** in the topic, in the format below.

**Done when:** every failure mode has a count from the evidence and example IDs, and every run has
a receipt.

## The artifact

```markdown
# Probe — <task> — <date>
Model: <name and version> · strongest per <paper or leaderboard> · decision D01

| ID | Failure mode (checkable) | Count | Examples | Run · evidence |
|----|--------------------------|-------|----------|----------------|
| P1 | <property of the inputs or outputs> | 37 / 500 | ex-12, ex-88, ex-301 | R01 · state/raw/runs/R01/preds.jsonl |

## Not covered
One model, one split, 500 examples, no temporal slice: a mode missing here is not absent.
```

## Before handing it to idea-forge

- Is each mode a genuine boundary, or a limitation the field map already records? A known one is
  cited by its anomaly or paper, not as a probe finding.
- Can you say **why** the model fails there, not only **that** it does? A mode with no candidate
  cause is still a finding, but write "cause unknown".
- Does the mode point at something to build or measure? If none does, say so; `idea-forge` will
  still work the anomalies.
