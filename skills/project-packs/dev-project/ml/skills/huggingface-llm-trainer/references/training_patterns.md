# Common Training Patterns

This guide provides common training patterns and use cases for TRL on Hugging Face Jobs. Launch on HF Jobs only if the project chose cloud runs and committed a budget; if the project keeps run records, record the run before launching it.

## Multi-GPU Training

Automatic distributed training across multiple GPUs. TRL/Accelerate handles distribution automatically:

```python
hf_jobs("uv", {
    "script": """
# Your training script here (same as single GPU)
# No changes needed - Accelerate detects multiple GPUs
""",
    "flavor": "a10g-largex2",  # 2x A10G GPUs
    "timeout": "4h",
    "secrets": {"HF_TOKEN": "$HF_TOKEN"}
})
```

**Tips for multi-GPU:**
- No code changes needed
- Use `per_device_train_batch_size` (per GPU, not total)
- Effective batch size = `per_device_train_batch_size` × `num_gpus` × `gradient_accumulation_steps`
- Monitor GPU utilization to ensure both GPUs are being used

## DPO Training (Preference Learning)

Train with preference data for alignment:

```python
hf_jobs("uv", {
    "script": """
# /// script
# dependencies = ["trl>=1.0.0", "transformers>=5.6.0", "trackio"]
# ///

from datasets import load_dataset
from trl import DPOTrainer, DPOConfig

dataset = load_dataset("trl-lib/ultrafeedback_binarized", split="train")

# Create train/eval split
dataset_split = dataset.train_test_split(test_size=0.1, seed=42)

config = DPOConfig(
    output_dir="dpo-model",
    push_to_hub=True,               # HF Jobs: the disk is ephemeral
    hub_private_repo=True,          # pushes are private
    hub_model_id="username/dpo-model",
    num_train_epochs=1,
    beta=0.1,  # KL penalty coefficient
    eval_strategy="steps",
    eval_steps=50,
    report_to="trackio",            # local by default from transformers 5.6 (no Space)
    run_name="baseline_run", # use a meaningful run name
    trackio_static_space_id=False,  # never sync a public static Trackio snapshot on push (transformers>=5.6)
    # max_length=1024,  # Default - only set if you need different sequence length
)

trainer = DPOTrainer(
    model="Qwen/Qwen2.5-0.5B-Instruct",  # Use instruct model as base
    train_dataset=dataset_split["train"],
    eval_dataset=dataset_split["test"],  # IMPORTANT: Provide eval_dataset when eval_strategy is enabled
    args=config,
)

trainer.train()   # the Trainer's Trackio callback finishes the run; trackio.finish() here would raise
trainer.push_to_hub()
""",
    "flavor": "a10g-large",
    "timeout": "3h",
    "secrets": {"HF_TOKEN": "$HF_TOKEN"}
})
```

**For DPO documentation:** Use `hf_doc_fetch("https://huggingface.co/docs/trl/dpo_trainer")`

## GRPO Training (Online RL)

Group Relative Policy Optimization for online reinforcement learning:

```python
hf_jobs("uv", {
    "script": "https://raw.githubusercontent.com/huggingface/trl/main/trl/scripts/grpo.py",
    "script_args": [
        "--model_name_or_path", "Qwen/Qwen2.5-0.5B-Instruct",
        "--dataset_name", "trl-lib/DeepMath-103K",   # prompt + solution columns
        "--reward_funcs", "accuracy_reward",          # required: no reward source -> ValueError
        "--output_dir", "grpo-model",
        "--push_to_hub",
        "--hub_private_repo", "True",
        "--hub_model_id", "username/grpo-model"
    ],
    "flavor": "a10g-large",
    "timeout": "4h",
    "secrets": {"HF_TOKEN": "$HF_TOKEN"}
})
```

`accuracy_reward` needs `math-verify`, which the script's dependency header does not list: add it to the job (`--with math-verify` with the `hf jobs uv run` CLI, `dependencies=["math-verify"]` with `HfApi().run_uv_job()`; through the `hf_jobs` MCP tool, unverified as of 2026-12-01).

**For GRPO documentation:** Use `hf_doc_fetch("https://huggingface.co/docs/trl/grpo_trainer")`

## Trackio Configuration

**Use sensible defaults for trackio setup.** See `references/trackio_guide.md` for complete documentation including grouping runs for experiments.

### Basic Pattern

With a TRL trainer, configure Trackio in the config. The Trainer's Trackio callback starts the run and finishes it when training ends (it also logs the training arguments and model config), so call neither `trackio.init()` (that opens a second run) nor `trackio.finish()` (with no run left, it raises `RuntimeError`). Trackio is local by default from transformers 5.6 (4.57–5.5 defaulted `trackio_space_id` to a public `trackio` Space), so require `transformers>=5.6.0`.

```python
SFTConfig(
    report_to="trackio",
    project="my-training",           # Trackio project (default "huggingface")
    run_name="baseline-run",         # Descriptive name user will recognize
    trackio_static_space_id=False,   # never sync a public static snapshot on a Hub push
    # Opt-in private Space only: trackio_space_id="username/trackio", hub_private_repo=True,
)
```

For a custom training loop, call Trackio directly (`name=`, not `run_name=`; without `space_id` it logs locally):

```python
import trackio

trackio.init(
    project="my-training",
    name="baseline-run",
    config={"model": "Qwen/Qwen2.5-0.5B", "dataset": "trl-lib/Capybara", "learning_rate": 2e-5},
)
# Your training code... trackio.log({"loss": loss})
trackio.finish()
```

### Grouping for Experiments (Optional)

When user wants to compare related runs, use the `group` parameter of `trackio.init()` (the Trainer callback does not set a group):

```python
# Hyperparameter sweep
trackio.init(project="hyperparam-sweep", name="lr-0.001", group="lr_0.001")
trackio.init(project="hyperparam-sweep", name="lr-0.01", group="lr_0.01")
```

## Pattern Selection Guide

| Use Case | Pattern | Hardware | Time |
|----------|---------|----------|------|
| SFT training | `scripts/train_sft_example.py` | a10g-large | 2-6 hours |
| Large dataset (>10K) | Multi-GPU | a10g-largex2 | 4-12 hours |
| Preference learning | DPO Training | a10g-large | 2-4 hours |
| Online RL | GRPO Training | a10g-large | 3-6 hours |

## Critical: Evaluation Dataset Requirements

**⚠️ IMPORTANT**: If you set `eval_strategy="steps"` or `eval_strategy="epoch"`, you **MUST** provide an `eval_dataset` to the trainer; otherwise creating the trainer raises `ValueError` ("you didn't pass an `eval_dataset` to `Trainer`").

### ✅ CORRECT - With eval dataset:
```python
dataset_split = dataset.train_test_split(test_size=0.1, seed=42)

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B",
    train_dataset=dataset_split["train"],
    eval_dataset=dataset_split["test"],  # ← MUST provide when eval_strategy is enabled
    args=SFTConfig(eval_strategy="steps", ...),
)
```

### ❌ WRONG - raises ValueError:
```python
trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B",
    train_dataset=dataset,
    # NO eval_dataset but eval_strategy="steps" ← ValueError when the trainer is created
    args=SFTConfig(eval_strategy="steps", ...),
)
```

### Option: Disable evaluation if no eval dataset
```python
config = SFTConfig(
    eval_strategy="no",  # ← Explicitly disable evaluation
    # ... other config
)

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B",
    train_dataset=dataset,
    # No eval_dataset needed
    args=config,
)
```

## Best Practices

1. **Use train/eval splits** - Create evaluation split for monitoring progress
2. **Enable Trackio** - Monitor progress in real-time
3. **Add 20-30% buffer to timeout** - Account for loading/saving overhead
4. **Test with TRL official scripts first** - Use maintained examples before custom code
5. **Always provide eval_dataset** - When using eval_strategy, or set to "no"
6. **Use multi-GPU for large models** - 7B+ models benefit significantly

## See Also

- `scripts/train_sft_example.py` - Complete SFT template with Trackio and eval split
- `scripts/train_dpo_example.py` - Complete DPO template
- `scripts/train_grpo_example.py` - Complete GRPO template
- `references/hardware_guide.md` - Detailed hardware specifications
- `references/training_methods.md` - Overview of all TRL training methods
- `references/troubleshooting.md` - Common issues and solutions
