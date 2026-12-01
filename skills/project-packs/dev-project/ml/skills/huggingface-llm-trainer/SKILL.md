---
name: huggingface-llm-trainer
description: >-
  Trains or fine-tunes language and vision-language models with TRL (SFT, DPO, GRPO, reward
  modeling) or Unsloth, on a local GPU by default and on Hugging Face Jobs only when the project has
  chosen and budgeted it: PEP 723 uv scripts, dataset-format checks, LoRA, hardware and cost
  estimates, GRPO reward design with reward-hacking checks, local Trackio monitoring, GGUF
  conversion. Use for LLM fine-tuning: "微调大模型", "SFT/DPO/GRPO 训练", "RL 后训练". Multi-node RL
  with a rollout engine belongs to verl.
license: Complete terms in LICENSE.txt
compatibility: "paid — optional billed path, free by default: a local CUDA GPU (Apple silicon for small runs) with uv; trl>=1.0, transformers>=5.6, peft>=0.18 on Python 3.11+; Hub downloads; the optional HF Jobs path is paid (Pro/Team/Enterprise plan, billed per hour)"
allowed-tools: Read Write Edit Bash
metadata:
  source: >-
    Vendored from huggingface/skills `skills/huggingface-llm-trainer` (Apache-2.0, see LICENSE.txt)
    at 88e864e; upstream removed the skill on 2026-11-26 (aafb3ad). Modified here: local-first
    workflow (script committed before any run, runs recorded first if the project keeps run
    records, HF Jobs only when chosen and budgeted), no Hub push by default and private when
    requested, TRL 1.x and transformers 5.x fixes checked against their source on 2026-12-01, and
    a GRPO section whose training-dynamics notes and reward-testing rule are adapted from
    Orchestra-Research/AI-Research-SKILLs `06-post-training/grpo-rl-training` (MIT) at 0a9ded4,
    with a reward-hacking check written here.
---

# TRL Training (local first; Hugging Face Jobs when chosen)

## Overview

Train language models with TRL (Transformer Reinforcement Learning). The default is the local
GPU: the script runs with `uv run`, and checkpoints and the final model land in `output_dir`.
Hugging Face Jobs (managed cloud GPUs, paid) is the alternative when the project has chosen it
and committed a budget; its environment is deleted when the job ends, so results are pushed to a
**private** Hub repo there.

**TRL provides multiple training methods:**
- **SFT** (Supervised Fine-Tuning) - Standard instruction tuning
- **DPO** (Direct Preference Optimization) - Alignment from preference data
- **GRPO** (Group Relative Policy Optimization) - Online RL with reward functions
- **Reward Modeling** - Train reward models for RLHF

**Method documentation:** https://huggingface.co/docs/trl (for example `/sft_trainer`,
`/dpo_trainer`, `/grpo_trainer`); query it through the docs MCP when one is available.

**See also:** `references/training_methods.md` for method overviews and selection guidance.

## When to Use This Skill

Use this skill when users want to:
- Fine-tune a language or vision-language model with TRL (SFT, DPO, GRPO, reward modeling)
- Run RL post-training with verifiable rewards on one node
- Convert trained models to GGUF for local deployment (Ollama, LM Studio, llama.cpp)
- Run the same training on Hugging Face Jobs, when the project has chosen it

Multi-node RL with a separate rollout engine (vLLM/SGLang) belongs to the `verl` skill.

### When to Use Unsloth

Use **Unsloth** (`references/unsloth.md`) instead of standard TRL when:
- **GPU memory is limited** (Unsloth reports ~60% less VRAM)
- **Speed matters** (Unsloth reports ~2x faster training)
- Training **large models (>13B)** where memory efficiency is critical
- Training **Vision-Language Models (VLMs)** with `FastVisionModel`

These are Unsloth's own figures; measure on your setup. Unsloth caps its TRL and Transformers
versions (unsloth 2026.11.13: trl<=1.15.0, transformers<=5.17.0, datasets<5), so pin the stack
from its PyPI metadata. See `scripts/unsloth_sft_example.py` for a training script.

## Ground Rules

1. **Script first, committed.** Copy a template from `scripts/` into the project's code
   repository, adapt it, and commit it before any run. A result is reproducible only from a
   committed script plus pinned model and dataset revisions.
2. **Record before launch.** If the project keeps run records, record each run (commit, config,
   where it runs, budget) before launching it, locally or on HF Jobs.
3. **Smoke test first.** Run the committed script locally with `SMOKE_TEST=1` (the templates cut
   the data and stop after a few steps) before any long or paid run.
4. **Where it runs is a decision.** The local GPU is the default. Use HF Jobs only when the project
   has chosen it and committed a budget; estimate the cost first (`scripts/estimate_cost.py`) and
   stop at the budget.
5. **Save locally; publish only on instruction.** `push_to_hub` stays off. Push only when the human
   asks, or on HF Jobs where the disk is ephemeral, and then to a private repo
   (`hub_private_repo=True`). The templates push only when `HUB_MODEL_ID` is set, and always
   privately.
6. **Track locally.** Trackio logs to a local database by default (`trackio show`). Sync to a Space
   only on request: set `trackio_space_id` together with `hub_private_repo=True`. Keep
   `trackio_static_space_id=False` (transformers >=5.6) whenever a run reports to Trackio and may
   push: otherwise each in-trainer push publishes a public static Trackio Space, and raises when
   the repo is private.
7. **Validation for decisions, test once.** Choose checkpoints and hyperparameters on a
   validation split; evaluate the test split once, for the final model.

## Local Script Execution

Scripts use PEP 723 inline dependencies. Run them with `uv run`:
```bash
uv run scripts/estimate_cost.py --help
uv run scripts/dataset_inspector.py --help
SMOKE_TEST=1 uv run scripts/train_sft_example.py   # after copying it into the project and committing
```

## Prerequisites Checklist

### Local runs
- A CUDA GPU (or Apple silicon for small models, see `references/local_training_macos.md`);
  check what is actually usable before sizing a run (the `get-available-resources` skill does
  this when installed).
- `uv` installed; Python 3.11+ (TRL 1.x and transformers 5.x require it).
- An HF token with read scope only for gated models or private datasets (`hf auth login`).

### Dataset requirements
- Dataset must exist on the Hub or be loadable via `datasets.load_dataset()`
- Format must match the method (SFT: "messages"/text/prompt-completion; DPO: chosen/rejected; GRPO: prompt-only plus the columns your reward functions read)
- **Validate unknown datasets** before GPU training (see Dataset Validation below)

### HF Jobs path only
- Hugging Face account with a [Pro](https://hf.co/pro), [Team](https://hf.co/enterprise), or [Enterprise](https://hf.co/enterprise) plan (Jobs require a paid plan)
- A token with write scope, passed as a job secret: `secrets={"HF_TOKEN": "$HF_TOKEN"}`
- **Timeout above the expected training time** (the default 30 min is too short; see Timeout Management)
- **Private Hub push enabled**, because the job's files are deleted when it ends: `push_to_hub=True`, `hub_private_repo=True`, `hub_model_id="username/model-name"` (the templates do this when `HUB_MODEL_ID` is set)

## Quick Start

**Tip for demos:** on small GPUs, omit `eval_dataset` and `eval_strategy` to save memory. Setting
an eval strategy without an `eval_dataset` fails immediately with a `ValueError`.

### Sequence Length Configuration

**TRL config classes use `max_length` (not `max_seq_length`)** to control tokenized sequence length:

```python
# ✅ CORRECT - If you need to set sequence length
SFTConfig(max_length=512)   # Truncate sequences to 512 tokens
DPOConfig(max_length=2048)  # Longer context (2048 tokens)

# ❌ WRONG - This parameter doesn't exist
SFTConfig(max_seq_length=512)  # TypeError!
```

**Default behavior:** `max_length=1024` (truncates from right). This works well for most training.

**When to override:**
- **Longer context**: Set higher (e.g., `max_length=2048`)
- **Memory constraints**: Set lower (e.g., `max_length=512`)
- **Vision models**: Set `max_length=None` (prevents cutting image tokens)

### Approach 1: Local UV script (default)

Copy `scripts/train_sft_example.py` (or the DPO/GRPO template) into the project's code
repository, set the model and dataset, commit, then:

```bash
SMOKE_TEST=1 uv run train_sft.py   # a few steps on a small slice
uv run train_sft.py                # full run; outputs in OUTPUT_DIR, metrics in local Trackio
```

The core of the SFT template, for reference:

```python
# /// script
# requires-python = ">=3.11"
# dependencies = ["trl>=1.0.0", "peft>=0.18.0", "transformers>=5.6.0", "accelerate>=1.12.0", "trackio"]
# ///
from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

dataset = load_dataset("trl-lib/Capybara", split="train")
split = dataset.train_test_split(test_size=0.1, seed=42)

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B",
    train_dataset=split["train"],
    eval_dataset=split["test"],
    peft_config=LoraConfig(r=16, lora_alpha=32),
    args=SFTConfig(
        output_dir="my-model",
        seed=42,
        num_train_epochs=3,
        eval_strategy="steps",
        eval_steps=50,
        warmup_steps=0.1,                # a float in [0, 1) is a fraction of total steps
        report_to="trackio",             # local Trackio database
        project="my-project",
        run_name="baseline",
        trackio_static_space_id=False,   # never publish a static Trackio Space
    ),
)
trainer.train()
trainer.save_model("my-model")
```

### Approach 2: TRL CLI and maintained scripts (local)

TRL ships maintained scripts and a `trl` CLI:

```bash
trl sft --model_name_or_path Qwen/Qwen2.5-0.5B --dataset_name trl-lib/Capybara --output_dir my-model
```

The scripts live at https://github.com/huggingface/trl/tree/main/trl/scripts. Pin the TRL version
you ran, and keep the exact command with the run.

### Approach 3: Hugging Face Jobs (paid; only when the project chose it)

Use this only when the project has chosen HF Jobs and committed a budget, after a local smoke
test, and after recording the run if the project keeps run records. Submit the **committed**
script: pass its contents inline to the `hf_jobs()` MCP tool (when that server is configured), or
use the `hf jobs` CLI with a URL to the committed file.

```python
hf_jobs("uv", {
    "script": "<contents of the committed train_sft.py>",
    "flavor": "a10g-large",
    "timeout": "2h",
    "secrets": {"HF_TOKEN": "$HF_TOKEN"},
    "env": {"HUB_MODEL_ID": "username/my-model"},  # the template then pushes, privately
})
```

#### Working with scripts

The `script` parameter accepts inline code or a URL. **Local file paths do not work**: jobs run in
isolated containers without your filesystem. Pass the committed file's contents inline, or a URL
that points at that committed file (a private Hub repo with `HF_TOKEN`, or the project's own
repository at a fixed commit). Do not upload scripts to a public repo to make them reachable.

```python
# ❌ These fail
hf_jobs("uv", {"script": "train.py"})
hf_jobs("uv", {"script": "/path/to/train.py"})
```

TRL's maintained scripts can be passed by raw URL, with a private push:

```python
hf_jobs("uv", {
    "script": "https://raw.githubusercontent.com/huggingface/trl/refs/heads/main/trl/scripts/sft.py",
    "script_args": [
        "--model_name_or_path", "Qwen/Qwen2.5-0.5B",
        "--dataset_name", "trl-lib/Capybara",
        "--output_dir", "my-model",
        "--push_to_hub", "--hub_private_repo", "True",
        "--hub_model_id", "username/my-model",
    ],
    "flavor": "a10g-large",
    "timeout": "2h",
    "secrets": {"HF_TOKEN": "$HF_TOKEN"},
})
```

Pin TRL's script by commit rather than `main` when the run must be reproducible.

#### HF Jobs CLI syntax

```bash
# ✅ CORRECT - flags BEFORE the script URL
hf jobs uv run --flavor a10g-large --timeout 2h --secrets HF_TOKEN "https://example.com/train.py"

# ❌ WRONG - "run uv" instead of "uv run"
hf jobs run uv "https://example.com/train.py" --flavor a10g-large

# ❌ WRONG - flags AFTER script URL (will be ignored!)
hf jobs uv run "https://example.com/train.py" --flavor a10g-large

# ❌ WRONG - "--secret" instead of "--secrets" (plural)
hf jobs uv run --secret HF_TOKEN "https://example.com/train.py"
```

Key rules: the command order is `hf jobs uv run`; all flags come before the script URL; use
`--secrets` (plural); the script URL is the last positional argument.

Check job status:
```bash
hf jobs ps                        # List all jobs
hf jobs logs <job-id>             # View logs
hf jobs inspect <job-id>          # Job details
hf jobs cancel <job-id>           # Cancel a job
```

After submitting, report the job ID, monitoring URL, expected time and estimated cost, then wait
for the user to ask for status; do not poll repeatedly.

The `trl-jobs` package (one-line SFT on HF Jobs) is not covered here: it pushes to the Hub by
default, which this skill does not do without the human's instruction.

## Hardware Selection

| Model Size | Local GPU (rough) | HF Jobs flavor | HF Jobs cost (approx/hr) |
|------------|------------------|----------------|--------------------------|
| <1B params | 8-16 GB | `t4-small` | ~$0.75 |
| 1-3B params | 16-24 GB | `t4-medium`, `l4x1` | ~$1.50-2.50 |
| 3-7B params | 24 GB with LoRA | `a10g-small`, `a10g-large` | ~$3.50-5.00 |
| 7-13B params | 40-80 GB with LoRA | `a10g-large`, `a100-large` | ~$5-10 |
| 13B+ params | 80 GB+ with LoRA/QLoRA | `a100-large`, `a10g-largex2` | ~$10-20 |

Prices are HF Jobs list prices from the upstream skill; check current pricing before budgeting.
**GPU flavors:** cpu-basic/upgrade/performance/xl, t4-small/medium, l4x1/x4,
a10g-small/large/largex2/largex4, a100-large, h100/h100x8.

**Guidelines:** use LoRA/PEFT for models >7B; multi-GPU is handled by TRL/Accelerate; start small.
See `references/hardware_guide.md` for detailed specifications.

## Saving Results

**Local (default):** checkpoints go to `output_dir` (`save_strategy`, `save_steps`,
`save_total_limit`); call `trainer.save_model(output_dir)` at the end. Nothing leaves the machine.

**On HF Jobs:** the environment is deleted when the job ends, so push to a private repo:

```python
SFTConfig(
    push_to_hub=True,
    hub_private_repo=True,               # private unless the human asks otherwise
    hub_model_id="username/model-name",
    hub_strategy="every_save",           # optional: push checkpoints too
)
```

and pass `secrets={"HF_TOKEN": "$HF_TOKEN"}` to the job. See `references/hub_saving.md`.

## Timeout Management (HF Jobs)

The default 30 minutes is too short for training.

| Scenario | Recommended | Notes |
|----------|-------------|-------|
| Quick demo (50-100 examples) | 10-30 min | Verify setup |
| Development training | 1-2 hours | Small datasets |
| Production (3-7B model) | 4-6 hours | Full datasets |
| Large model with LoRA | 3-6 hours | Depends on dataset |

Add a 20-30% buffer for model/dataset loading, checkpoint saving and pushes. On timeout the job
is killed and unsaved progress is lost; `hub_strategy="every_save"` keeps pushed checkpoints.

## Cost

Local runs cost only the machine's time. HF Jobs bills per hour of the chosen flavor and needs a
paid plan, so it runs only when the project has chosen it and committed a budget (GPU-hours or
money). Estimate before launching:

```bash
uv run scripts/estimate_cost.py \
  --model Qwen/Qwen2.5-7B \
  --dataset trl-lib/Capybara \
  --hardware a10g-large \
  --dataset-size 16000 \
  --epochs 3
```

The output includes estimated time, cost and a recommended timeout. Stop when the committed budget
is spent, and report spend against it.

## Choose a Base Model

`scripts/hf_benchmarks.py` lists benchmark leaderboards on the Hub, to find candidate base
models within size and hardware limits:

```bash
uv run scripts/hf_benchmarks.py --help
uv run scripts/hf_benchmarks.py search --query ocr
uv run scripts/hf_benchmarks.py leaderboard allenai/olmOCR-bench
```

A leaderboard position is self-reported context, not a decision: which base model and baselines a
study uses belongs to the project's plan. Record the chosen model's revision (commit hash).

## Example Training Scripts

Templates (local first; push only when `HUB_MODEL_ID` is set, always private; local Trackio):

- **`scripts/train_sft_example.py`** - SFT with LoRA, eval split, checkpoints
- **`scripts/train_dpo_example.py`** - DPO for preference learning
- **`scripts/train_grpo_example.py`** - GRPO with a verifiable reward (`trl.rewards.accuracy_reward` on `trl-lib/DeepMath-103K`), including a reward probe before training
- **`scripts/unsloth_sft_example.py`** - Unsloth text LLM training (faster, less VRAM)

All support `SMOKE_TEST=1` for a short first run. Copy one into the project and commit it before
running.

## Monitoring and Tracking

**Trackio** logs locally by default: `report_to="trackio"` with `project` and `run_name` in the
config, then `trackio show` for the dashboard. See `references/trackio_guide.md`.

- Keep the config minimal: hyperparameters plus model and dataset ids and revisions.
- Name runs so the human will recognise them; group related runs under one `project`.
- A Space dashboard only on request: `trackio_space_id="username/trackio"` with
  `hub_private_repo=True` and `trackio_static_space_id=False`. Auto-created Spaces are public
  unless made private.
- Do not call `trackio.init()` or `trackio.finish()` yourself when the trainer reports to
  Trackio: the trainer's callback starts and finishes its own run, a manual run is replaced, and
  in trackio 0.45 `finish()` with no active run raises at the end of the script.

## Dataset Validation

**Validate dataset format BEFORE launching GPU training: format mismatches are the most common
cause of failed training runs.** DPO is especially strict (`prompt`, `chosen`, `rejected`).

Run the bundled inspector locally (it reads the Hub's dataset viewer API; no GPU, no cost):

```bash
uv run scripts/dataset_inspector.py --dataset username/dataset-name --split train
```

**Always validate** unknown or custom datasets, any DPO dataset, and anything not explicitly
TRL-formatted. Known TRL-ready datasets such as `trl-lib/Capybara` and
`HuggingFaceH4/ultrachat_200k` can skip it.

The output marks each training method:

- **`✓ READY`** - Dataset is compatible, use directly
- **`✗ NEEDS MAPPING`** - Compatible but needs preprocessing (mapping code provided)
- **`✗ INCOMPATIBLE`** - Cannot be used for this method

When mapping is needed, the output includes copy-paste mapping code, for example:

```python
def format_for_dpo(example):
    return {
        'prompt': example['instruction'],
        'chosen': example['chosen_response'],
        'rejected': example['rejected_response'],
    }
dataset = dataset.map(format_for_dpo, remove_columns=dataset.column_names)
```

## GRPO: Reward Functions, Training Dynamics and Reward Hacking

GRPO samples a group of completions per prompt (`num_generations`), scores them with reward
functions, and moves the policy toward the completions that beat their group's mean. It is only
as good as its rewards.

### Reward functions

TRL calls each reward function with `prompts`, `completions` and `completion_ids`, plus every
dataset column other than the prompt, and expects one float per completion (return `None` for a
sample the function does not apply to, for example a coding reward on a math prompt). Write them as `def my_reward(completions, **kwargs) -> list[float]`. Built-ins live in
`trl.rewards` (for example `accuracy_reward`, which needs `math-verify`).

```python
def format_reward(completions, **kwargs):
    """1.0 when the completion has a reasoning block followed by an answer block."""
    import re
    pattern = r"<reasoning>.*?</reasoning>\s*<answer>.*?</answer>"
    texts = [c[0]["content"] for c in completions]   # conversational datasets
    return [1.0 if re.search(pattern, t, re.DOTALL) else 0.0 for t in texts]
```

Design rules: give each function one job (correctness, format, length) and combine a few;
prefer partial credit where the task allows it; weight correctness above format.

### Test each reward function on its own before training

Call every reward function on hand-written completions before spending GPU time: a correct
answer, a wrong answer, an empty or truncated one, a format-only answer with no content, and an
answer that games the parser (an extra `\boxed{}`, a repeated answer). Check that each gets the
score you intend. `scripts/train_grpo_example.py` runs such a probe before training. Then train
with one reward function first and add the others one at a time.

### Reading GRPO training curves

- **Loss is not a progress signal.** With `beta > 0` the loss starts near 0 and rises as the
  policy moves away from the reference, because it tracks the KL term; that is expected. TRL 1.x
  defaults to `beta=0.0` (no KL term, so no `kl` metric is logged). Watch rewards instead.
- **`reward`** (and each reward function's mean) should rise over steps.
- **`reward_std` falling toward 0** means the completions in a group have become alike: the model
  is collapsing to one response, and the advantages that drive learning vanish.
  `frac_reward_zero_std` rising says the same from the other side.
- **KL growing fast** (when `beta > 0`) means the policy is drifting too far: lower the learning
  rate or raise `beta`.
- **Reward stuck** means the reward is too harsh or the task too hard for the model: check the
  reward on samples, add partial credit, or start from a stronger base model.

### Reward-hacking check (before trusting a reward gain)

A rising reward shows the policy found what the reward pays for, not that it solved the task.
Before reporting a gain:

1. **Read samples.** Inspect completions at several checkpoints, especially the highest-reward
   ones. Look for degenerate patterns: repeated answers, answer spam inside the parsed field,
   empty reasoning, special tokens, language switching, truncation exploits.
2. **Score with a different judge.** Evaluate a held-out set with a metric that was not the
   training reward (a stricter verifier, exact task accuracy, unit tests, or a human sample). A
   training reward that climbs while the held-out metric is flat or falls is reward hacking.
3. **Check correlates.** Plot reward against completion length and against format-only reward;
   a gain explained by length or formatting alone is not a capability gain.
4. **Keep guards.** A KL term (`beta > 0`), length limits, or penalties for malformed output limit
   exploits; record which guards and reward weights the run used.

### Common pitfalls

| Problem | Symptom | Solution |
|---------|---------|----------|
| Mode collapse | All completions in a group identical, `reward_std` → 0 | Raise sampling temperature or `num_generations`; add a diversity or format-variety term |
| No learning | Flat rewards | Check reward logic on samples; raise LR modestly; check the base model can solve some prompts |
| OOM | GPU memory exceeded | Reduce `num_generations` or `max_completion_length`; use LoRA |
| Slow training | Generation dominates step time | `use_vllm=True` (colocate mode), Unsloth, shorter completions |
| Format ignored | Model doesn't follow the structure | Raise the format reward's weight; add partial credit |

## Converting Models to GGUF

After training, convert models to **GGUF** for llama.cpp, Ollama, LM Studio and other local
inference tools. GGUF supports 4-, 5- and 8-bit quantization (a 7B model is typically 2-8 GB
instead of 14 GB). Run `scripts/convert_to_gguf.py` locally; it writes the GGUF files to a local
directory and uploads only when `OUTPUT_REPO` is set, to a private repo. See
`references/gguf_conversion.md` for options, hardware requirements and troubleshooting.

## Common Training Patterns

See `references/training_patterns.md` for detailed examples: quick demo, production with
checkpoints, multi-GPU training, DPO, and GRPO.

## Common Failure Modes

### Out of Memory (OOM)

**Fix (try in order):**
1. Reduce batch size: `per_device_train_batch_size=1`, increase `gradient_accumulation_steps=8`. Effective batch size is `per_device_train_batch_size` x `gradient_accumulation_steps`.
2. Activation checkpointing: TRL configs enable it by default; in plain transformers >=5.23 the argument is `activation_checkpointing=True` (`gradient_checkpointing` is a deprecated alias).
3. LoRA/QLoRA, a shorter `max_length`, or a larger GPU.

### Dataset Misformatted

Validate first with the inspector (see Dataset Validation), check its markers, and apply the
mapping code it prints.

### Job Timeout (HF Jobs)

1. Check logs for actual runtime: `hf jobs logs <job-id>`
2. Increase timeout with buffer (add ~30% to the estimate)
3. Or reduce training: fewer epochs, a smaller dataset, `max_steps`
4. Save checkpoints: `save_strategy="steps"`, `save_steps=500`, `hub_strategy="every_save"`

### Hub Push Failures (only when pushing)

1. Job secrets include `HF_TOKEN`; the token has write scope
2. Config has `push_to_hub=True`, `hub_private_repo=True`, `hub_model_id="username/model-name"`
3. Verify auth: `hf auth whoami`

### Missing Dependencies

Add them to the PEP 723 header:
```python
# /// script
# requires-python = ">=3.11"
# dependencies = ["trl>=1.0.0", "peft>=0.18.0", "transformers>=5.6.0", "trackio", "missing-package"]
# ///
```

See `references/troubleshooting.md` for the complete troubleshooting guide.

## Resources

### References (in this skill)
- `references/training_methods.md` - Overview of SFT, DPO, GRPO, KTO, PPO, Reward Modeling
- `references/training_patterns.md` - Common training patterns and examples
- `references/unsloth.md` - Unsloth for fast training (~2x speed, 60% less VRAM by its own figures)
- `references/gguf_conversion.md` - GGUF conversion guide
- `references/trackio_guide.md` - Trackio monitoring setup
- `references/hardware_guide.md` - Hardware specs and selection
- `references/hub_saving.md` - Hub pushes and authentication
- `references/troubleshooting.md` - Common issues and solutions
- `references/local_training_macos.md` - Local training on macOS
- `references/reliability_principles.md` - Failure-prevention principles

### Scripts (in this skill)
- `scripts/train_sft_example.py`, `scripts/train_dpo_example.py`, `scripts/train_grpo_example.py` - Templates
- `scripts/unsloth_sft_example.py` - Unsloth text LLM training template
- `scripts/dataset_inspector.py` - Dataset format validation (runs locally)
- `scripts/estimate_cost.py` - Time and cost estimates for HF Jobs
- `scripts/convert_to_gguf.py` - GGUF conversion
- `scripts/hf_benchmarks.py` - Benchmark leaderboard search

### External Links
- [TRL Documentation](https://huggingface.co/docs/trl)
- [TRL Jobs Training Guide](https://huggingface.co/docs/trl/en/jobs_training)
- [HF Jobs Documentation](https://huggingface.co/docs/huggingface_hub/guides/jobs)
- [TRL Scripts](https://github.com/huggingface/trl/tree/main/trl/scripts)
- [UV Scripts Guide](https://docs.astral.sh/uv/guides/scripts/)

## Key Takeaways

1. **Commit the script first**, record the run if the project keeps run records, smoke-test locally
2. **Local by default**; HF Jobs only when chosen and budgeted, with a cost estimate and a timeout
3. **No public uploads**: push only on instruction or on HF Jobs, always private
4. **Trackio stays local**; keep `trackio_static_space_id=False` whenever a run may push
5. **Validate dataset format** before training
6. **GRPO**: test each reward function alone, watch `reward_std`, and check for reward hacking before trusting a gain
7. **Choose hardware for the model size**; use LoRA for models >7B
