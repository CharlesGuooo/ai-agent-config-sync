# Benchmark and Dataset Papers

A benchmark or dataset paper contributes a measurement: something the field could not measure
before, measured well. It does not win by beating baselines, so a method-paper outline sends it in
the wrong direction. Venue rules (the NeurIPS Evaluations & Datasets track, Croissant metadata,
hosting requirements) are in `venue-templates`; this file covers the argument and the write-up.

## How It Differs From a Method Paper

| | Method paper | Benchmark or dataset paper |
|---|---|---|
| The contribution | a technique | an evaluation dimension, a dataset, or both |
| What the introduction argues | the key idea works | the current measurements miss something that matters |
| The heaviest section | Method | construction and evaluation design |
| What experiments are for | showing the method beats baselines | showing where and why current models fail |
| A typical Figure 1 | the method pipeline | one concrete item from the benchmark, with how models fail on it |

## 1. Establish the Gap in What Is Measured

Start from the existing evaluations, not from the new data.

1. **Map the landscape.** Tabulate the closest existing benchmarks against the dimensions that
   matter (task scope, scale, what is scored, granularity, realism). This usually becomes
   Table 1. State the search boundary behind it (where and how the benchmarks were found) and
   name the nearest existing benchmark. Fill the row for the new benchmark only with properties
   it measurably has.
2. **Name the blind spot.** A gap worth a paper is structural, not "more data". It usually takes
   one of three forms:
   - a capability next to the measured one goes unmeasured (models are scored on the answer, never
     on whether they chose a valid procedure to reach it);
   - every existing benchmark shares an assumption that real use breaks (one correct output per
     input, when real inputs are ambiguous);
   - the scoring is too coarse to say which part of the capability failed.
3. **Test the gap before building anything.** It should matter to real users or systems; be
   measurable with a concrete metric; not be closable by adding a few items to an existing
   benchmark; and point to work the field could do next. A gap that fails one of these needs
   rethinking, not better prose.
4. **State it plainly and specifically**: what existing benchmarks measure, the assumption they
   rest on, why that assumption fails, and what goes wrong for a model that scores well anyway.
   The statement must be accurate; it need not be surprising.

## 2. Introduction

A workable order:

1. The task, why it matters, and one concrete running example (see `introduction.md`).
2. The limitations of existing benchmarks: at most three, each tied to a specific blind spot.
3. The research questions the benchmark answers, usually two or three: how to measure the blind
   spot, where current models fail on it, and how they compare with people where that matters.
4. What a good benchmark for this needs (quality, coverage, scale, reproducibility, resistance to
   contamination).
5. The benchmark itself, in one paragraph.
6. Contributions, as many as the claims licence supports.

## 3. Design and Construction

- **Scope in both directions.** List what the benchmark evaluates and what it deliberately does
  not, with a reason for each exclusion. Reviewers ask "why not X?" first.
- **Taxonomy.** Choose the structure that lets results say where models fail: categories crossed
  with difficulty, phenomenon types crossed with severity, or a hierarchy of quality dimensions.
- **Construction.** Sources, generation, annotation protocol, quality control, splits and
  descriptive statistics, each specific enough for another team to repeat. Report annotator
  agreement and how disagreements were resolved.
- **Scoring.** For each dimension: the metric, how it is computed, and whether it is automatic,
  model-judged or human-judged. A model-as-judge score is used only after it has been validated
  against human judgements on the same items, and the validation is reported.
- **Contamination.** Training-set overlap, prompt or template leakage, and data produced by
  models that may have seen the test material, which carries contamination into "new" items.
  Say how each was prevented or measured, and how the benchmark will be versioned when it
  saturates.
- **Difficulty.** Report how the strongest current models actually score on each difficulty
  level; a benchmark that is already solved measures little. Do not set a difficulty target from
  folklore.

Gap analysis, construction and difficulty calibration are design work: they belong in the
project's experimental design before data is built, and the paper reports what was decided.

## 4. Experiments, Organised by Research Question

- One subsection per research question, each with what was varied, what was held fixed, the
  metric and the figure or table that answers it.
- **Which models.** Cover the axes the research questions need (open and closed, scale,
  architecture, specialisation), within the project's committed budget. A paid API model is a
  cost decision for the human, and every evaluation run is recorded like any other run if the
  project keeps run records.
- **Fair treatment.** The same prompting, decoding, parsing and tuning effort for every model,
  reported. Under-tuned baselines invalidate a benchmark as surely as a method paper.
- **Protocol.** Prompts, output extraction, temperature, number of repetitions and the variance
  across them.
- **The main table** lists every model on every dimension, grouped by family, with human
  performance where it was measured.

## 5. Findings

State each finding as a numbered, bolded sentence after the analysis that supports it, then give:

1. the evidence (models, conditions, numbers);
2. the scope it holds in;
3. what it implies for future work.

A finding must be specific and supported. It does not have to be surprising: report what the
data show, including the expected and the null, and never select findings for surprise. Findings
are claims, so they fall under the claims licence like any other.

## 6. What Not to Add

- **A companion method** (a model trained on the benchmark) is a second paper's worth of claims.
  Add one only if it is part of the selected idea; adding it later changes the selected idea and
  is the human's decision.
- **"The first benchmark for X."** Write "not located within the documented search boundary" and
  name the nearest benchmark.

## 7. Release Checklist

- Licence for the data and for the code; terms of the sources the data came from.
- Hosting the reviewers can reach without contacting the authors, and long-term availability.
- A datasheet or data card: collection process, intended use, known limitations.
- Machine-readable metadata if the venue requires it (see `venue-templates`).
- The evaluation script, runnable.
- A maintenance plan: who maintains it, how errors are reported, when versions change.
- Ethics: personal data, consent, harmful content, and responsible-use terms.
- A limitations section that covers the benchmark's own blind spots.

Method credit: the structure of this file re-expresses ideas from HKUSTDial/Supervisor-Skills
(`benchmark-paper-template`) in our own words; no text was taken.
