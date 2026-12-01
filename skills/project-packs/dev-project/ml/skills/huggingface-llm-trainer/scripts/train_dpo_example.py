#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "trl>=1.0.0",
#     "transformers>=5.6.0",
#     "accelerate>=1.12.0",
#     "trackio",
# ]
# ///

"""
DPO training example for preference learning (local first).

DPO (Direct Preference Optimization) trains on preference pairs (chosen vs rejected responses)
without a separate reward model.

Default: trains on the local GPU, saves to OUTPUT_DIR, logs to a local Trackio database (view with
`trackio show`), and pushes nothing. Commit this script in the project's code repository first,
and record the run before launching it if the project keeps run records.

    SMOKE_TEST=1 uv run train_dpo_example.py   # tiny slice, a few steps: run this first
    uv run train_dpo_example.py

Push only when the human asks; the repo is always private:

    HUB_MODEL_ID=<user>/<repo> uv run train_dpo_example.py

On Hugging Face Jobs (paid; only when chosen and budgeted) pass HUB_MODEL_ID in the job's env,
because the job's disk is deleted when it ends.
"""

import os

from datasets import load_dataset
from trl import DPOConfig, DPOTrainer

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"  # DPO starts from an instruct-tuned model
OUTPUT_DIR = "qwen-dpo-aligned"
HUB_MODEL_ID = os.environ.get("HUB_MODEL_ID")  # unset: nothing is pushed
SMOKE_TEST = os.environ.get("SMOKE_TEST") == "1"

dataset = load_dataset("trl-lib/ultrafeedback_binarized", split="train")
if SMOKE_TEST:
    dataset = dataset.select(range(200))
split = dataset.train_test_split(test_size=0.1, seed=42)
train_dataset, eval_dataset = split["train"], split["test"]
print(f"Train: {len(train_dataset)} pairs, eval: {len(eval_dataset)} pairs")

config = DPOConfig(
    output_dir=OUTPUT_DIR,
    seed=42,
    # Hub: off unless HUB_MODEL_ID is set, and then private
    push_to_hub=bool(HUB_MODEL_ID),
    hub_model_id=HUB_MODEL_ID,
    hub_private_repo=True,
    hub_strategy="every_save",
    # DPO-specific
    beta=0.1,  # strength of the implicit KL constraint (higher = stay closer to the reference)
    # Training
    num_train_epochs=1,  # DPO typically needs fewer epochs than SFT
    max_steps=5 if SMOKE_TEST else -1,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=4,
    learning_rate=5e-7,  # DPO uses a much lower LR than SFT
    # max_length=1024,  # TRL default; set only if you need a different sequence length
    warmup_steps=0.1,  # fraction of total steps (transformers 5.x)
    lr_scheduler_type="cosine",
    # Logging & checkpointing
    logging_steps=10,
    save_strategy="steps",
    save_steps=100,
    save_total_limit=2,
    # Evaluation: only with an eval_dataset
    eval_strategy="steps",
    eval_steps=100,
    # Monitoring: a local Trackio database unless trackio_space_id is set
    report_to="trackio",
    project=OUTPUT_DIR,
    run_name="baseline-run",
    # With report_to="trackio", every in-trainer push would otherwise publish a public static
    # Trackio Space (and fail when hub_private_repo=True); never do that by default.
    trackio_static_space_id=False,
)

trainer = DPOTrainer(
    model=MODEL,
    train_dataset=train_dataset,
    eval_dataset=eval_dataset,
    args=config,
)

trainer.train()
trainer.save_model(OUTPUT_DIR)
print(f"Saved to {OUTPUT_DIR}")

if HUB_MODEL_ID:
    trainer.push_to_hub()
    print(f"Pushed (private) to https://huggingface.co/{HUB_MODEL_ID}")
