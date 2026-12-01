---
name: repro-pack
compatibility: "offline — Python stdlib only; no network, no credentials"
description: >-
  Assembles a reproducibility package for an ML paper so a reviewer can re-run it: code, configs,
  exact environment, seeds and results, plus REPRODUCE.md and a filled reproducibility checklist,
  answered from the project's run records when it keeps them. Runs an anonymisation pass before a
  double-blind code release. Use for "make this reproducible", "prepare the code release", "repro
  package", "复现包", "代码匿名化", "what do I need to ship for reproducibility". Not for general
  repo cleanup or packaging non-ML software.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
metadata:
  category: research
  tags: [reproducibility, ml, artifact, neurips-checklist, release, anonymisation]
---

# Repro Pack (ML reproducibility bundle)

Turn a working experiment directory into a self-contained, re-runnable package.
Reproducibility for an ML paper = **code + configs + exact environment + seeds + the
command that produced each number or figure**. Pre-registration is a separate record: if the
project has `PREREGISTER-*.md` files (from falsification-design) and the paper reports against
them, point to them from REPRODUCE.md.

## Workflow

### 1. Scaffold + capture (script)
```
python scripts/assemble.py --project <experiment-dir> --out <repro-dir> [--runs <run-records.jsonl>]
```
This creates `<repro-dir>/` with:
- `code/` — source copied from the project (excludes `.git`, venvs, `__pycache__`,
  `data/`, `checkpoints/`, `wandb/`, large binaries).
- `configs/` — any `*.yaml/*.yml/*.json/*.toml/*.cfg` configs found.
- `env/` — `requirements.freeze.txt` (`pip freeze`), `python_version.txt`, and a copy
  of `requirements.txt` / `pyproject.toml` / `environment.yml` if present; conda export
  if conda is active.
- `results/` — copied `metrics*.json`, `*.csv`, and key figures (`*.png/*.pdf`) it finds.
- `seeds_found.txt` — every seed-setting call it detected (so none are left implicit).
- `REPRODUCE.md` — a template you then fill in.
- `MANIFEST.txt` + `reproducibility-checklist.md` — inventory + the checklist.

The script copies no raw datasets by default (size/privacy); pass `--include-data`
only for small public sample data. It uses only stdlib + `pip` — no extra installs.

### 2. Answer from the run records (when the project keeps them)
If the project records each run before it spends compute (the exact command, the code commit,
the device, the GPU-hours), pass those records with `--runs`. The file is JSON Lines, one object
per line; lines that share an `id` (or `run_id`) are merged, later fields winning. The fields
read are `command`/`cmd`, `code.commit`/`commit`, `code.dirty`/`dirty`, `device`/`hardware`,
`where`, `config`, `image`, `status` and `cost.gpu_hours`/`gpu_hours`.

It adds:
- to REPRODUCE.md, one block per run with its command, commit, device, config, image and
  GPU-hours, saying plainly when the commit is missing or the tree was dirty (then the exact code
  is not recoverable from the record);
- to the checklist, a "From run records" section: how many runs record each field, which runs
  lack it, and two GPU-hour totals, every recorded run (failed and killed ones included) and the
  runs that finished ok. Those are the two numbers a venue's compute question asks for.

It never copies host names, output paths or repository URLs out of the records; they can
identify the authors. Then map every table, figure and headline number to the run that produced
it. A number with no run behind it is a gap: re-run it under a record or remove the number. Never
supply a commit from memory or from today's working tree.

### 3. Fill in REPRODUCE.md (agent + user)
Make every result reproducible by **exact command**. For each table/figure in the
paper, write the literal command that regenerates it, e.g.:
```
## Table 2 (main results)
python code/train.py --config configs/main.yaml --seed 0
# -> writes results/metrics_main.json (Acc 81.3)
```
Specify: data access (download script / DOI / "available on request"), hardware
(GPU model, count, CUDA version), expected runtime, and any non-determinism caveats
(cuDNN nondeterminism, AMP, multi-GPU reduction order). Pin every model, dataset and code
dependency the results rely on to a fixed version: a Hugging Face repository with its revision
(commit hash), a git commit, or a Zenodo DOI, never "latest" or a moving branch.

### 4. Verify the checklists
Go through `reproducibility-checklist.md` and mark each item, then the venue's own checklist:
`venue-templates` in `~/research-project/manuscript/` maps each NeurIPS checklist question to the
record that answers it (its `references/checklists.md`). Anything you cannot check is a
reproducibility gap to fix before submission — surface it explicitly rather than leaving it blank.

### 5. Anonymise before a double-blind release
Before the package reaches the reviewers of a double-blind venue:
```
python scripts/anon_check.py <repro-dir> --identity "First Last" --identity <username> \
    --identity <lab or institution> --identity <GitHub / Hugging Face / W&B account>
```
- **Fails (exit 1)** on identity terms (in file contents and file paths), home-directory paths
  (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>`), e-mail addresses, `.git` and
  `.gitmodules`, notebook outputs, PDF author fields, compiled Python files and `__pycache__`,
  W&B run directories and `.DS_Store` files. It adds the OS user, the home directory and
  git's user name and e-mail to your terms unless you pass `--no-defaults`.
- **Lists for review** without failing: accounts named in URLs, full commit hashes (a public
  repository can be found from one) and copyright lines (a vendored dependency keeps its own).
- Fix each leak in the package, not in the project: relative paths or environment variables
  instead of absolute paths, cleared notebook outputs, stripped PDF metadata, no git metadata.
  Re-run until it exits 0, then read the review list.
- It cannot see names inside images, checkpoints or data files, author-specific dataset or model
  names, links to personal pages, or the history of any repository you link. Check those by hand.
- Release a fresh copy, never the project's repository history. Where the anonymous copy goes
  (a supplementary archive, or an anonymised repository link if the venue allows one) is the
  author's decision under the venue's rules; this skill uploads nothing.

## Notes
- Determinism: prefer fixed seeds + logged seeds over "averaged over 3 runs" alone;
  if results are stochastic, report mean±std and the seeds used.
- Environment: `pip freeze` is the floor; pin CUDA/cuDNN/driver in REPRODUCE.md too,
  since ML results are sensitive to them.
- Keep the package buildable from `code/` + `env/` alone on a clean machine — that's
  the test a reviewer applies.
- Tests: `python -B -m unittest discover -s scripts/tests -p "check_*.py"` (offline fixtures only).
