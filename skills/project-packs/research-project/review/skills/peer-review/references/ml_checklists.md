# Checklists for ML and AI Papers

This file replaced a catalogue of clinical and biomedical reporting guidelines (trial, protocol,
diagnostic-accuracy, animal and omics standards) and its selector script, which sat outside this
pack's AI-research scope. The principles below come from that catalogue's introduction; the
checklists are the ones already named in `references/evidence_hierarchy.md`. Check each one
against the target venue's current call before relying on it: venues revise their checklists
every year.

## What a checklist does—and does not do

A reporting checklist identifies information that should be reported so readers can understand and appraise a study. It is not, by itself:

- A method for designing or conducting the study
- A risk-of-bias tool
- A statistical reanalysis
- A measure of truth, importance, novelty, or manuscript merit
- A publication recommendation

Checklist completion must never be converted automatically into a quality score. A fully reported study can have serious design problems; an incompletely reported study may be impossible to assess. Record missing information as a reporting gap, then separately assess any design, conduct, analysis, reproducibility, or ethics concern using appropriate evidence and expertise.

## Which checklist applies

1. Identify the **artifact**: an empirical paper, a dataset or benchmark, a released model, or a
   combination.
2. Identify the **venue and track**, and read that venue's current checklist and reviewer
   guidelines. The venue's own list overrides everything below.
3. Record each item as `reported`, `partly_reported`, `not_reported`, `not_applicable`, or
   `not_assessed`, with the manuscript location. Explain `not_applicable`; it is not a defect.
4. Keep reporting coverage separate from methodological appraisal.

| Artifact | Checklists to start from |
|---|---|
| Empirical ML paper | The venue's paper checklist, for example the NeurIPS Paper Checklist (https://neurips.cc/public/guides/PaperChecklist); the ML Reproducibility Checklist (https://www.cs.mcgill.ca/~jpineau/ReproducibilityChecklist.pdf) |
| Dataset or benchmark | Datasheets for Datasets (Gebru et al., https://arxiv.org/abs/1803.09010); the track's own dataset requirements, such as hosting, licence and documented evaluation splits |
| Released model | Model Cards (Mitchell et al., https://arxiv.org/abs/1810.03474) |
| Any artifact | Released code, configs, seeds, and environment specification (container or lockfile) |

If the paper also reports a human-subject study (annotation, a user study, a deployment with
people), check the venue's human-subjects and ethics requirements, and use the external reporting
standard the venue names rather than choosing one yourself.

If no suitable checklist exists, say so. Do not force the nearest checklist or invent one.

## Coverage language for reviews

Use:

> “The checklist answer on compute resources says ‘Yes’, but the paper does not state the hardware or the GPU-hours behind Table 3. Please add both, or correct the checklist answer.”

Avoid:

> “The manuscript answers 12 of 16 checklist items and is therefore weak.”

Report item identifiers only as navigation aids. Never turn coverage into a percentage or a merit score.
