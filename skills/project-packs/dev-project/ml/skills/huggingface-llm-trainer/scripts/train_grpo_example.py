#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "trl>=1.0.0",
#     "transformers>=5.6.0",
#     "accelerate>=1.12.0",
#     "math-verify>=0.8.0",
#     "trackio",
# ]
# ///

"""
GRPO training example for online RL with a verifiable reward (local first).

GRPO (Group Relative Policy Optimization) samples several completions per prompt and pushes the
policy toward the completions that score above their group's mean. It needs a reward source:
here TRL's `accuracy_reward`, which checks a boxed final answer against the dataset's `solution`
column with math-verify.

Default: trains on the local GPU, saves to OUTPUT_DIR, logs to a local Trackio database (view with
`trackio show`), and pushes nothing. Commit this script in the project's code repository first,
and record the run before launching it if the project keeps run records.

    SMOKE_TEST=1 uv run train_grpo_example.py   # reward probe plus a few steps: run this first
    uv run train_grpo_example.py

Push only when the human asks; the repo is always private:

    HUB_MODEL_ID=<user>/<repo> uv run train_grpo_example.py

TRL's maintained script is an alternative: https://raw.githubusercontent.com/huggingface/trl/main/trl/scripts/grpo.py
(pass --reward_funcs accuracy_reward and add math-verify to its dependencies).
"""

import os

from datasets import load_dataset
from trl import GRPOConfig, GRPOTrainer
from trl.rewards import accuracy_reward

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"  # GRPO starts from an instruct-tuned model
OUTPUT_DIR = "qwen-grpo-math"
HUB_MODEL_ID = os.environ.get("HUB_MODEL_ID")  # unset: nothing is pushed
SMOKE_TEST = os.environ.get("SMOKE_TEST") == "1"

dataset = load_dataset("trl-lib/DeepMath-103K", split="train")  # columns: prompt, solution
if SMOKE_TEST:
    dataset = dataset.select(range(64))

# Test the reward function on its own before spending GPU time: a correct boxed answer should
# score high and a non-answer low. If both score the same, fix the reward before training.
row = dataset[0]
good = [{"role": "assistant", "content": "The answer is \\boxed{" + str(row["solution"]) + "}."}]
bad = [{"role": "assistant", "content": "I do not know."}]
print("reward probe (expect high, then low):", accuracy_reward([good, bad], solution=[row["solution"]] * 2))

config = GRPOConfig(
    output_dir=OUTPUT_DIR,
    seed=42,
    # Hub: off unless HUB_MODEL_ID is set, and then private
    push_to_hub=bool(HUB_MODEL_ID),
    hub_model_id=HUB_MODEL_ID,
    hub_private_repo=True,
    hub_strategy="every_save",
    # Training
    num_train_epochs=1,
    max_steps=5 if SMOKE_TEST else -1,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=4,
    num_generations=8,  # group size; must divide the effective batch
    learning_rate=1e-6,
    warmup_steps=0.1,  # fraction of total steps (transformers 5.x)
    lr_scheduler_type="cosine",
    # beta defaults to 0.0 in TRL 1.x: no KL term, so no `kl` metric is logged
    # Logging & checkpointing
    logging_steps=10,
    save_strategy="steps",
    save_steps=100,
    save_total_limit=2,
    # Monitoring: a local Trackio database unless trackio_space_id is set
    report_to="trackio",
    project=OUTPUT_DIR,
    run_name="baseline-run",
    # With report_to="trackio", every in-trainer push would otherwise publish a public static
    # Trackio Space (and fail when hub_private_repo=True); never do that by default.
    trackio_static_space_id=False,
)

trainer = GRPOTrainer(
    model=MODEL,
    reward_funcs=accuracy_reward,
    args=config,
    train_dataset=dataset,
)

trainer.train()
trainer.save_model(OUTPUT_DIR)
print(f"Saved to {OUTPUT_DIR}")

if HUB_MODEL_ID:
    trainer.push_to_hub()
    print(f"Pushed (private) to https://huggingface.co/{HUB_MODEL_ID}")
