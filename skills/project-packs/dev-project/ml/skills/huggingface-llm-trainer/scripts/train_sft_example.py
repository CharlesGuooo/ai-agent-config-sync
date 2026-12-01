#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "trl>=1.0.0",
#     "peft>=0.18.0",
#     "transformers>=5.6.0",
#     "accelerate>=1.12.0",
#     "trackio",
# ]
# ///

"""
SFT training example with LoRA (local first).

Default: trains on the local GPU, saves checkpoints and the final model to OUTPUT_DIR, logs
metrics to a local Trackio database (view with `trackio show`), and pushes nothing.

Before running: commit this script in the project's code repository, and if the project keeps
run records, record the run first.

    SMOKE_TEST=1 uv run train_sft_example.py   # tiny slice, a few steps: run this first
    uv run train_sft_example.py

Push only when the human asks; the repo is always private:

    HUB_MODEL_ID=<user>/<repo> uv run train_sft_example.py

On Hugging Face Jobs (paid; only when the project chose it and committed a budget) the job's disk
is deleted when it ends, so pass HUB_MODEL_ID to keep a private copy:

    hf_jobs("uv", {"script": "<contents of the committed file>", "flavor": "a10g-large",
                   "timeout": "3h", "secrets": {"HF_TOKEN": "$HF_TOKEN"},
                   "env": {"HUB_MODEL_ID": "<user>/<repo>"}})
"""

import os

from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

MODEL = "Qwen/Qwen2.5-0.5B"
OUTPUT_DIR = "qwen-capybara-sft"
HUB_MODEL_ID = os.environ.get("HUB_MODEL_ID")  # unset: nothing is pushed
SMOKE_TEST = os.environ.get("SMOKE_TEST") == "1"

dataset = load_dataset("trl-lib/Capybara", split="train")
if SMOKE_TEST:
    dataset = dataset.select(range(200))
split = dataset.train_test_split(test_size=0.1, seed=42)
train_dataset, eval_dataset = split["train"], split["test"]
print(f"Train: {len(train_dataset)} examples, eval: {len(eval_dataset)} examples")

config = SFTConfig(
    output_dir=OUTPUT_DIR,
    seed=42,
    # Hub: off unless HUB_MODEL_ID is set, and then private
    push_to_hub=bool(HUB_MODEL_ID),
    hub_model_id=HUB_MODEL_ID,
    hub_private_repo=True,
    hub_strategy="every_save",
    # Training
    num_train_epochs=3,
    max_steps=5 if SMOKE_TEST else -1,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=4,
    learning_rate=2e-5,
    # max_length=1024,  # TRL default; set only if you need a different sequence length
    warmup_steps=0.1,  # a float in [0, 1) is a fraction of total steps (transformers 5.x)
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

peft_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "v_proj"],
)

trainer = SFTTrainer(
    model=MODEL,
    train_dataset=train_dataset,
    eval_dataset=eval_dataset,
    args=config,
    peft_config=peft_config,
)

trainer.train()
trainer.save_model(OUTPUT_DIR)
print(f"Saved to {OUTPUT_DIR}")

if HUB_MODEL_ID:
    trainer.push_to_hub()
    print(f"Pushed (private) to https://huggingface.co/{HUB_MODEL_ID}")
