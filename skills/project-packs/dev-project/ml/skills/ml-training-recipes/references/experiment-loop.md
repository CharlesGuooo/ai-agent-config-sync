# Fixed-Budget Experiment Loop (autoresearch pattern)

A workflow for rapid ML experimentation, drawn from Karpathy's autoresearch project.
Use this when iterating on architecture or hyperparameters and you want to run many quick experiments.

## Core idea

Run every experiment with a **fixed time budget** (e.g., 5 minutes) so results are directly comparable.
The key insight: wall-clock time is a better per-run budget unit than steps or epochs because it
naturally accounts for throughput differences between configs.

Short runs make it easy to launch dozens of them (about 12 an hour at 5 minutes each), so the loop
needs a **total** budget as well as a per-run one. Decide it before the first run.

## Before the first run

- **Total budget.** If the project has a committed compute budget (GPU-hours or money), the loop
  stops when it is spent. If it has none, write down an explicit cap now (N runs or H hours) and stop
  there. Running out of ideas is not the stopping rule; the cap is.
- **Selection data.** Every keep/discard decision reads a validation split (e.g. a pinned validation
  shard). The test split never enters the loop: once a split has steered selection it is a
  validation split, and its score is no longer a test result. Many decisions against one validation
  split make its score optimistic, so confirm the final candidate once on held-out data.
- **Run records.** If the project keeps run records (receipts, a runs log), each run is recorded
  **before** it launches, naming the commit it runs. A record must keep resolving, so a commit that a
  record or a results row names is never deleted.

## The experiment loop

Run each experiment on its own branch, so a discarded experiment keeps its commit:

```
1. Read current state (results.tsv, train.py) and how much of the total budget is spent
2. Decide what to try next (one change at a time)
3. git switch -c exp/<short-name>        # branch from the current best commit
4. Modify train.py; git commit -m "description of change"
5. If the project keeps run records, record this run (commit, config, budget) now
6. Run training (with timeout)
7. Parse the validation metric from stdout
8. Decision:
   - If val_bpb improved → KEEP: git switch main && git merge --ff-only exp/<short-name>
   - If val_bpb worsened → DISCARD: git switch main (the commit stays on exp/<short-name>)
   - If crashed → FIX trivial bugs and retry, or LOG and move on
9. Append result to results.tsv (commit, validation metric, memory, status, description)
10. Stop if the total budget is spent; otherwise repeat
```

Never discard by resetting a branch hard or by deleting an experiment branch: both destroy the
commit that a results row or run record names. If one branch per experiment is too heavy, tag the
commit (`git tag exp/<short-name>`) and undo it with `git revert --no-edit HEAD`.

## Results tracking

```
commit    val_bpb   memory_gb  status   description
a1b2c3d   0.9979    44.0       keep     baseline
b2c3d4e   0.9932    44.2       keep     increase matrix LR to 0.04
c3d4e5f   1.0050    44.0       discard  switch to GeLU activation
d4e5f6g   0.0000    0.0        crash    double model width (OOM)
```

## Key principles

### Single-file constraint
Confine all changes to one file (e.g., `train.py`). This makes diffs reviewable and rollbacks clean.
Everything — model, optimizer, data loading, evaluation — lives in one file during experimentation.
Refactor into modules only after the experiment phase.

### Keep/discard discipline
- **Keep**: val metric improved (or equal with less memory/time)
- **Discard**: val metric worsened, regardless of how clever the idea was. Discarding moves the
  main branch back; it never deletes the experiment's commit.
- **Validation only**: decisions read the validation metric. A test-split number is computed once,
  for the final candidate, and never feeds back into the loop.
- **The simplicity criterion**: all else being equal, simpler is better. Removing something and
  getting equal results is a great outcome — it means the removed thing was dead weight.

### Crash recovery
- **Trivial crash** (typo, shape mismatch): fix and retry the same experiment
- **Fundamental crash** (OOM, numerical instability): log as `crash`, move on
- **Timeout** (>2x budget): kill the process, log as `timeout`

### Fixed budget comparison
```python
import time

TIME_BUDGET = 300  # 5 minutes
t_start = time.time()

for step in range(max_steps):
    # ... training step ...
    elapsed = time.time() - t_start
    if elapsed >= TIME_BUDGET:
        break
```

## Tokenizer training

When training from scratch, train a BPE tokenizer on your data:

```python
import rustbpe

# GPT-4 split pattern (handles code, numbers, whitespace well)
SPLIT_PATTERN = r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]++[\r\n]*|\s*[\r\n]|\s+(?!\S)|\s+"""

# Train tokenizer
tokenizer = rustbpe.Tokenizer()
tokenizer.train(
    text_iterator,        # yields text chunks
    vocab_size=8192,      # small vocab for quick experiments; 32K+ for production
    split_pattern=SPLIT_PATTERN,
    special_tokens=["<|bos|>"]
)

# Build token_bytes lookup for BPB evaluation
token_bytes = torch.zeros(vocab_size, dtype=torch.long)
for i in range(vocab_size):
    token_bytes[i] = len(tokenizer.decode([i]).encode("utf-8"))
```

### Vocab size tradeoffs

| Vocab Size | Use Case | Notes |
|-----------|----------|-------|
| 4K-8K | Quick experiments, small models | Faster tokenizer training, more tokens per doc |
| 32K | Standard LLM pretraining | Good balance of compression and vocab coverage |
| 64K-128K | Multilingual, code-heavy | Better compression but larger embedding table |

## Data preparation

### Shard-based train/val split
```python
# Use last shard as validation (always the same data for consistent eval)
shard_files = sorted(glob("data/shard_*.bin"))
val_shard = shard_files[-1]       # pinned validation
train_shards = shard_files[:-1]   # everything else
```

Split by shard, not by random sampling — this ensures no data leakage and makes
the val set deterministic across experiments.

## Environment setup

```python
import os
os.environ["PYTORCH_ALLOC_CONF"] = "expandable_segments:True"  # BEFORE torch import
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"               # clean logs

import torch
```

Setting `PYTORCH_ALLOC_CONF` before importing torch is important — it configures the
CUDA allocator at initialization time.
