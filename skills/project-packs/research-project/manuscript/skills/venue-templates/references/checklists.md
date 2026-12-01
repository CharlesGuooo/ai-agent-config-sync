# Conference Paper Checklists

Checklists change between years and between tracks of the same conference. Fill the checklist
file shipped in the current author kit, not a copy from memory or from this page, and keep its
headings and questions unchanged.

## NeurIPS Paper Checklist

Re-checked against the 2026 kit (`checklist.tex` in
https://media.neurips.cc/Conferences/NeurIPS2026/Formatting_Instructions_For_NeurIPS_2026.zip)
and the guide at https://neurips.cc/public/guides/PaperChecklist on 2026-12-01.

- **Mandatory.** Papers without the checklist are desk rejected. It follows the references and
  the optional technical appendices, and does not count toward the page limit.
- **Answers** use the kit's macros, `\answerYes{}`, `\answerNo{}` or `\answerNA{}`, each followed by
  a one- or two-sentence justification. The 2026 kit asks for the justification even for NA,
  while the guide page calls it optional: follow the kit.
- "No" or "NA" is not in itself grounds for rejection, but a No or NA on Claims reads badly.
  Answer honestly: reviewers are asked not to penalise honest limitations.
- The Position Paper Track needs no checklist (see `conferences_formatting.md`).

| # | Kit heading | What to check | Answered from |
|---|---|---|---|
| 1 | Claims | Abstract and introduction claim only what the results show; contributions, assumptions and limits are stated | The licensed restatements in `CLAIMS-LICENCE.md`, when the project has one: every claim in the abstract and introduction is one of them |
| 2 | Limitations | A limitations section covering strong assumptions, robustness to their violation, scope, and what affects performance | The licence's H column: each `H: bounded` claim's boundary, at the place the licence names |
| 3 | Theory assumptions and proofs | Every assumption stated; complete proofs (appendix allowed) with intuition in the main text | The theorems and their proofs |
| 4 | Experimental result reproducibility | Enough information to reproduce the main results, whatever the release plan | The run records, through `repro-pack`'s REPRODUCE.md |
| 5 | Open access to data and code | Code, data and exact commands to reproduce the main results, with environment details | The `repro-pack` package (`code/`, `env/`, REPRODUCE.md), anonymised for review with its `anon_check.py` |
| 6 | Experimental setting/details | Data splits, hyperparameters and how they were chosen | The configs named in the run records; the preregistration (`PREREGISTER-*.md`) if there is one |
| 7 | Experiment statistical significance | Error bars, intervals or tests, what they mean, how they were computed, and the number of runs | The analysis plan and the seeds in the run records |
| 8 | Experiments compute resources | Worker type, memory and time per run, and whether the whole project used more compute than the reported experiments | `repro-pack`'s "From run records" section: GPU-hours over all runs (failed ones included) and over the runs that finished; devices |
| 9 | Code of ethics | The paper conforms to the NeurIPS Code of Ethics; deviations explained | The authors' review of the Code |
| 10 | Broader impacts | Positive and negative societal impacts, and mitigations where relevant | The authors' assessment |
| 11 | Safeguards | Controlled release for models or data with high risk of misuse | The release plan |
| 12 | Licenses for existing assets | Creators credited; licence, version and terms of each dataset, model and code base used | The bibliography, with dataset and model versions pinned |
| 13 | New assets | New datasets, models or code documented (datasheet or model card) and licensed | The release checklist in `paper-writing`'s `references/benchmark-paper.md` |
| 14 | Crowdsourcing and research with human subjects | Full instructions, screenshots and compensation for crowd workers or participants | The study protocol |
| 15 | Institutional review board (IRB) approvals or equivalent for research with human subjects | Approval or exemption obtained; risks described (anonymised at submission) | The approval record |
| 16 | Declaration of LLM usage | Whether an LLM is an important, original or non-standard component of the core method; LLM help limited to writing or editing needs no declaration | The method; `latex-paper-en`'s `references/venues/ai-disclosure.md` for venue policies |

Rows 4–8 are where run records pay off: a project that records each run's command, commit,
device and GPU-hours can answer them from the record instead of from memory. A question the
records cannot answer is a gap to report, never an answer to fill in by hand.

## ICML

Re-check against the current ICML call before relying on any of this (last read upstream for the
2024–25 cycles).

- **Impact statement.** ICML has asked for a broader-impact statement at the end of the paper,
  before the references, outside the page limit: potential positive and negative impacts,
  mitigations, who is affected.
- **Reproducibility:** data splits, hyperparameters with search ranges and the selection method,
  compute, code availability.
- **Statistics:** error bars, what they are (standard deviation or standard error), number of
  runs, significance tests when comparing methods.
- **Anonymisation:** no names, acknowledgments, grant numbers or identifiable repository URLs;
  prior work cited in the third person. ICML 2026 required an anonymous code branch frozen at the
  deadline (see `conferences_formatting.md`).

## ICLR

- **LLM use:** ICLR 2026 requires a description of the precise role of LLMs when they played a
  significant role in research ideation or writing, in a dedicated section (an appendix is
  allowed); undisclosed significant use risks desk rejection. Grammar help does not need it.
- A reproducibility statement and an ethics statement are encouraged.
- Reciprocal reviewing applies to authors; read the current call for the thresholds.

## ACL / ARR

- A **Limitations** section is required, after the conclusion and outside the page limit.
- The Responsible NLP checklist: bias, fairness and dual use; for human evaluation, annotator
  details, agreement and compensation; language coverage where relevant.

## Universal Pre-Submission Checklist

Paper content
- [ ] Abstract within the venue's limit; main content within the page limit
- [ ] Every claim is a licensed restatement (or, without a licence, has its evidence in the paper)
- [ ] Limitations section present, each limitation tied to the claim it bounds
- [ ] References complete and verified (`latex-paper-en`'s `references/citations/verification.md`)
- [ ] Every figure and table has a self-contained caption

Formatting
- [ ] The current year's template for the exact track; margins, fonts and spacing untouched
- [ ] Anonymity requirements met in the PDF, supplementary material and any linked code
- [ ] Page numbers or line numbers as the review format requires

Technical
- [ ] Error bars or intervals, with what they mean and how many runs
- [ ] Baselines appropriate and equally tuned
- [ ] Hyperparameters and compute stated

Reproducibility
- [ ] Code and data availability stated (or the reason they cannot be released)
- [ ] Environment and exact commands documented (`repro-pack`)

Ethics
- [ ] Broader impacts considered; licences of existing assets respected; IRB or equivalent obtained when needed

Final checks
- [ ] PDF compiles cleanly; figures render; citations resolve
- [ ] Supplementary material organised and within size limits
- [ ] The venue checklist completed

Sources: adapted from Orchestra-Research/AI-Research-SKILLs,
`20-ml-paper-writing/ml-paper-writing/references/checklists.md`, MIT, (c) 2025 Claude AI Research
Skills Contributors. Changed here: NeurIPS item headings and answer rules re-checked against the
2026 kit on 2026-12-01; the "Answered from" column added; numbers that were not re-verified
removed; the page-limit table and template locations dropped.
