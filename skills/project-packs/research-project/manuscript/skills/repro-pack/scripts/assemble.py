#!/usr/bin/env python3
"""Assemble an ML reproducibility package from an experiment directory.

Copies code + configs, snapshots the environment, detects seeds, gathers results,
and writes REPRODUCE.md + MANIFEST + a reproducibility checklist. Stdlib + pip only;
copies no raw datasets unless --include-data.

With --runs, it also reads the project's run records (JSON Lines, one object per
line; several lines may share an "id" and are merged, later fields winning) and
writes each run's command, code commit, device and GPU-hours into REPRODUCE.md,
plus the counts the venue checklist asks about. Host names and output paths in
the records are never copied: they can identify the authors.

Usage:
    python assemble.py --project <experiment-dir> --out <repro-dir> [--include-data]
                       [--runs <runs.jsonl>]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

CODE_EXT = (".py", ".ipynb", ".sh", ".cu", ".cpp", ".h", ".hpp", ".pyx")
CONFIG_EXT = (".yaml", ".yml", ".json", ".toml", ".cfg", ".ini")
FIG_EXT = (".png", ".pdf", ".svg")
EXCLUDE_DIRS = {".git", "__pycache__", "node_modules", "wandb", "checkpoints",
                "ckpt", "ckpts", "data", "datasets", "outputs", "logs", ".venv",
                "venv", "env", ".idea", ".vscode", "runs"}
SEED_RE = re.compile(
    r"(manual_seed|np\.random\.seed|random\.seed|seed_everything|set_seed|"
    r"torch\.cuda\.manual_seed(_all)?|pl\.seed_everything|\bseed\s*=\s*\d+)", re.I)


def _walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in EXCLUDE_DIRS and not d.startswith(".")]
        for fn in fns:
            yield os.path.join(dp, fn)


def _copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        shutil.copy2(src, dst)
        return True
    except Exception as e:
        sys.stderr.write(f"  skip {src}: {e}\n")
        return False


# ---- run records -------------------------------------------------------------

OK_STATUSES = {"ok", "success", "succeeded", "completed", "finished"}


def _first(rec, *keys):
    """First present, non-empty value among the dotted keys ("code.commit")."""
    for key in keys:
        val = rec
        for part in key.split("."):
            val = val.get(part) if isinstance(val, dict) else None
        if val is not None and val != "":
            return val
    return None


def _merge(into, rec):
    for key, val in rec.items():
        if isinstance(val, dict) and isinstance(into.get(key), dict):
            into[key] = {**into[key], **val}
        else:
            into[key] = val


def load_runs(path):
    """Read JSON Lines run records; records sharing an id merge, later fields winning."""
    merged, order = {}, []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}: line {n} is not JSON ({e.msg})") from None
            if not isinstance(rec, dict):
                raise ValueError(f"{path}: line {n} is not a JSON object")
            rid = str(rec.get("id") or rec.get("run_id") or f"line-{n}")
            if rid not in merged:
                merged[rid] = {}
                order.append(rid)
            _merge(merged[rid], rec)
    runs = []
    for rid in order:
        rec = merged[rid]
        dirty = _first(rec, "code.dirty", "dirty")
        runs.append({
            "id": rid,
            "command": _first(rec, "command", "cmd"),
            "commit": _first(rec, "code.commit", "commit", "code_commit", "git_commit"),
            "repo": _first(rec, "code.repo", "repo"),
            "dirty": dirty if isinstance(dirty, bool) else None,
            "device": _first(rec, "device", "hardware", "gpu"),
            "where": _first(rec, "where"),
            "config": _first(rec, "config"),
            "image": _first(rec, "image"),
            "status": _first(rec, "status"),
            "gpu_hours": _first(rec, "cost.gpu_hours", "gpu_hours"),
        })
    return runs


def _hours(run):
    try:
        return float(run["gpu_hours"])
    except (TypeError, ValueError):
        return None


def _num(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def runs_markdown(runs):
    """REPRODUCE.md section: one block per run. Hosts, output paths and repo URLs are left out."""
    lines = ["", "## Runs (from the project's run records)", "",
             "Map every reported table, figure and number to the run below that produced it.", ""]
    for run in runs:
        lines.append(f"### {run['id']} ({run['status'] or 'status not recorded'})")
        lines.append(f"- Command: `{run['command']}`" if run["command"] else "- Command: no command recorded")
        if not run["commit"]:
            lines.append("- Code: no commit recorded; the exact code is not recoverable from the record")
        elif run["dirty"]:
            lines.append(f"- Code: commit `{run['commit']}` with uncommitted changes; "
                         "the exact code is not recoverable from the record")
        else:
            lines.append(f"- Code: commit `{run['commit']}`")
        device = run["device"] or "no device recorded"
        lines.append(f"- Device: {device}" + (f" ({run['where']})" if run["where"] else ""))
        if run["config"]:
            lines.append(f"- Config: `{run['config']}`")
        if run["image"]:
            lines.append(f"- Image: `{run['image']}`")
        hours = _hours(run)
        lines.append(f"- Compute: {_num(hours)} GPU-hours" if hours is not None
                     else "- Compute: no GPU-hours recorded")
        lines.append("")
    return "\n".join(lines)


def _item(label, runs, ok, problems):
    """One checklist line: ticked only when every run satisfies `ok`."""
    good = sum(1 for r in runs if ok(r))
    notes = [f"{name}: {', '.join(ids)}" for name, ids in problems if ids]
    tick = "x" if good == len(runs) else " "
    return f"- [{tick}] {label} ({good}/{len(runs)}" + "".join(f"; {n}" for n in notes) + ")"


def runs_checklist(runs):
    """Checklist section answered from the run records."""
    ids = lambda pred: [r["id"] for r in runs if pred(r)]  # noqa: E731
    lines = ["", f"## From run records ({len(runs)} runs)", ""]
    lines.append(_item("Every run records its exact command", runs, lambda r: r["command"],
                       [("missing", ids(lambda r: not r["command"]))]))
    lines.append(_item("Every run names a code commit with no uncommitted changes", runs,
                       lambda r: r["commit"] and not r["dirty"],
                       [("missing", ids(lambda r: not r["commit"])),
                        ("uncommitted changes", ids(lambda r: r["commit"] and r["dirty"]))]))
    lines.append(_item("Every run records its device", runs, lambda r: r["device"],
                       [("missing", ids(lambda r: not r["device"]))]))
    lines.append(_item("Every run records its GPU-hours", runs, lambda r: _hours(r) is not None,
                       [("missing", ids(lambda r: _hours(r) is None))]))
    total = sum(h for h in (_hours(r) for r in runs) if h is not None)
    ok_total = sum(h for h in (_hours(r) for r in runs
                               if str(r["status"] or "").lower() in OK_STATUSES) if h is not None)
    devices = {}
    for r in runs:
        if r["device"]:
            devices.setdefault(r["device"], []).append(r["id"])
    lines += ["",
              f"Compute, for the venue's compute question: {_num(total)} GPU-hours across every "
              f"recorded run, failed and killed runs included; {_num(ok_total)} GPU-hours in runs "
              "that finished ok. Say which of these the paper's reported experiments used.",
              "Devices: " + ("; ".join(f"{d} ({', '.join(rs)})" for d, rs in devices.items())
                             or "none recorded") + ".", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--include-data", action="store_true")
    ap.add_argument("--runs", help="JSON Lines run records (command, code commit, device, GPU-hours)")
    args = ap.parse_args()

    proj = os.path.abspath(os.path.expanduser(args.project))
    out = os.path.abspath(os.path.expanduser(args.out))
    if not os.path.isdir(proj):
        sys.exit(f"project dir not found: {proj}")
    runs = None
    if args.runs:
        try:
            runs = load_runs(os.path.expanduser(args.runs))
        except (OSError, ValueError) as e:
            sys.stderr.write(f"cannot read run records: {e}\n")
            sys.exit(2)
    os.makedirs(out, exist_ok=True)
    manifest, seeds = [], []
    n_code = n_cfg = n_res = 0

    for path in _walk(proj):
        rel = os.path.relpath(path, proj)
        ext = os.path.splitext(path)[1].lower()
        base = os.path.basename(path).lower()
        dest = None
        if ext in CODE_EXT:
            dest = os.path.join(out, "code", rel); n_code += 1
        elif base.startswith("metrics") or ext == ".csv":
            dest = os.path.join(out, "results", os.path.basename(path)); n_res += 1
        elif ext in FIG_EXT:
            dest = os.path.join(out, "results", "figures", os.path.basename(path)); n_res += 1
        elif ext in CONFIG_EXT:
            dest = os.path.join(out, "configs", os.path.basename(path)); n_cfg += 1
        if dest and _copy(path, dest):
            manifest.append(os.path.relpath(dest, out))
        # seed detection on code
        if ext == ".py":
            try:
                for i, line in enumerate(open(path, encoding="utf-8", errors="ignore"), 1):
                    if SEED_RE.search(line):
                        seeds.append(f"{rel}:{i}: {line.strip()[:120]}")
            except Exception:
                pass

    # environment snapshot
    envdir = os.path.join(out, "env"); os.makedirs(envdir, exist_ok=True)
    with open(os.path.join(envdir, "python_version.txt"), "w") as fh:
        fh.write(sys.version + "\n")
    try:
        fr = subprocess.run([sys.executable, "-m", "pip", "freeze"],
                            capture_output=True, text=True, timeout=120)
        open(os.path.join(envdir, "requirements.freeze.txt"), "w").write(fr.stdout)
    except Exception as e:
        sys.stderr.write(f"  pip freeze failed: {e}\n")
    for fn in ("requirements.txt", "pyproject.toml", "environment.yml", "setup.py"):
        p = os.path.join(proj, fn)
        if os.path.exists(p):
            _copy(p, os.path.join(envdir, fn))
    if os.environ.get("CONDA_PREFIX"):
        try:
            ce = subprocess.run(["conda", "env", "export"], capture_output=True,
                                text=True, timeout=120)
            if ce.returncode == 0:
                open(os.path.join(envdir, "conda-environment.yml"), "w").write(ce.stdout)
        except Exception:
            pass

    open(os.path.join(out, "seeds_found.txt"), "w", encoding="utf-8").write(
        "\n".join(seeds) or "(no explicit seed-setting calls found — add them!)\n")

    # checklist + REPRODUCE template (+ the run-record sections when --runs was given)
    checklist = CHECKLIST + (runs_checklist(runs) if runs else "")
    reproduce = REPRODUCE_TMPL.format(project=os.path.basename(proj)) + (runs_markdown(runs) if runs else "")
    open(os.path.join(out, "reproducibility-checklist.md"), "w", encoding="utf-8").write(checklist)
    open(os.path.join(out, "REPRODUCE.md"), "w", encoding="utf-8").write(reproduce)
    open(os.path.join(out, "MANIFEST.txt"), "w", encoding="utf-8").write(
        "\n".join(sorted(manifest)) + "\n")

    print(f"repro package -> {out}")
    print(f"  code files: {n_code}  configs: {n_cfg}  result/figure files: {n_res}")
    print(f"  seeds detected: {len(seeds)}  (see seeds_found.txt)")
    if runs is not None:
        print(f"  run records: {len(runs)} (written to REPRODUCE.md and the checklist)")
    if not args.include_data:
        print("  NOTE: raw datasets NOT copied (use --include-data for small public samples).")
    print("Next: fill REPRODUCE.md with exact per-result commands + hardware, then walk the checklist.")


CHECKLIST = """# Reproducibility checklist (NeurIPS-style)

## Code & instructions
- [ ] All training/eval code included and runnable from `code/`
- [ ] Exact command for every reported number/figure (in REPRODUCE.md)
- [ ] Configs for all reported runs in `configs/`

## Data
- [ ] Data access documented (download script / DOI / license / "on request")
- [ ] Preprocessing scripts included and deterministic
- [ ] Train/val/test splits specified (and split code/seed provided)

## Environment
- [ ] `env/requirements.freeze.txt` present
- [ ] Python version recorded; CUDA / cuDNN / driver versions in REPRODUCE.md
- [ ] Hardware (GPU model, count, memory) documented

## Experiments
- [ ] Seeds fixed and logged (`seeds_found.txt`); stochastic results report mean +/- std
- [ ] Hyperparameters fully specified (no "tuned by hand" gaps)
- [ ] Compute budget / expected runtime per experiment stated
- [ ] Known sources of nondeterminism noted (cuDNN, AMP, multi-GPU reduction)

## Results
- [ ] Raw `metrics*.json` / logs included in `results/`
- [ ] Figures regenerable from included code + results
"""

REPRODUCE_TMPL = """# Reproducing: {project}

## Environment
- Python: see `env/python_version.txt`
- Install: `pip install -r env/requirements.freeze.txt`  (or `env/requirements.txt`)
- Hardware: <GPU model x count, RAM>  |  CUDA <ver>  cuDNN <ver>  driver <ver>
- Expected total runtime: <fill>

## Data
- Source / download: <script or DOI or link>
- Preprocessing: `python code/<prep>.py ...`

## Reproduce each result
<!-- one block per table/figure, with the EXACT command -->
### Table 1 / Figure 1 (<name>)
```
python code/<train>.py --config configs/<cfg>.yaml --seed 0
# -> results/<metrics>.json  (<metric> = <value>)
```

## Notes / caveats
- Nondeterminism: <e.g. cuDNN benchmark on; AMP; multi-GPU all-reduce order>
- Seeds used: see `seeds_found.txt`
"""

if __name__ == "__main__":
    main()
