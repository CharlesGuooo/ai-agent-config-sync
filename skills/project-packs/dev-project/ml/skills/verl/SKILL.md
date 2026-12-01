---
name: verl
description: >-
  RL post-training of LLMs and VLMs at scale with verl (HybridFlow): GRPO, PPO, DAPO, RLOO
  and REINFORCE++ with FSDP/FSDP2 or Megatron training and vLLM/SGLang rollouts, custom reward
  functions, multi-turn tool rollouts, multi-node Ray. Use when RL post-training needs a rollout
  engine or more than one node: "大规模 RL 后训练", "verl GRPO", "多机 PPO". Single-node TRL runs
  belong to huggingface-llm-trainer.
license: MIT
compatibility: "local-tools — multi-GPU CUDA 12.8+ nodes with Ray; verl 0.9.1 (Python 3.10-3.12): verl[vllm] pins vllm 0.24.0 and torch 2.11.0, verl[sglang] pins sglang 0.5.12; Hugging Face model downloads"
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  skill-author: Orchestra Research
  last-reviewed: "2026-12-01"
  source: >-
    Adapted from Orchestra-Research/AI-Research-SKILLs `06-post-training/verl` (MIT) at 6f8bdc0.
---

# verl: Volcano Engine Reinforcement Learning for LLMs

verl is a flexible, efficient, and production-ready RL training library for large language models from ByteDance's Seed team. It implements the HybridFlow framework (EuroSys 2025) and powers models like Doubao-1.5-pro achieving O1-level performance on math benchmarks.

This guide targets **verl 0.9.1**. Every config key below exists in `verl/trainer/config/_generated_ppo_trainer.yaml` at tag `v0.9.1`, the flattened reference for the whole config tree.

## When to Use verl

**Choose verl when you need:**
- Production-ready RL training at scale (tested up to 671B parameters)
- Flexibility to swap backends (FSDP ↔ Megatron-LM ↔ vLLM ↔ SGLang)
- Support for multiple RL algorithms (PPO, GRPO, RLOO, REINFORCE++, DAPO)
- Multi-turn rollout with tool calling for agentic workflows
- Vision-language model RL training

**Consider alternatives when:**
- You need Megatron-native training → use **slime** or **miles**
- You want PyTorch-native abstractions with Monarch → use **torchforge**
- You only need simple SFT/DPO → use **TRL** or **Axolotl**

## Key Features

- **Training backends**: FSDP, FSDP2, Megatron-LM
- **Rollout engines**: vLLM, SGLang, TensorRT-LLM (`actor_rollout_ref.rollout.name`: `vllm`, `sglang`, `trtllm`)
- **Algorithms**: PPO, GRPO, DAPO, RLOO, ReMax, REINFORCE++, SPIN, SPPO
- **Models**: Qwen-3, Llama-3.1, DeepSeek, Gemma-2 (0.5B to 671B)
- **Advanced**: LoRA RL, sequence parallelism, expert parallelism, multi-turn tools

## Installation

Requirements: Python 3.10-3.12 and CUDA 12.8 or newer.

```bash
# Option 1: pip install (verl[vllm] pins vllm==0.24.0 and torch==2.11.0)
pip install "verl[vllm]==0.9.1"   # or "verl[sglang]==0.9.1" (pins sglang==0.5.12)

# Option 2: Docker (recommended for production)
docker pull verlai/verl:vllm024.latest   # or verlai/verl:sgl0512.latest

# Option 3: From source with uv (upstream's workflow; there is no separate install step)
git clone https://github.com/verl-project/verl.git
cd verl
UV_RUN="uv run --frozen --all-packages --extra vllm --extra fsdp"
$UV_RUN python3 -m verl.trainer.main_ppo ... \
    ray_kwargs.ray_init.runtime_env.py_executable="${UV_RUN}"   # Ray workers use the same env
```

The training-side extras (`fsdp`, `megatron`) take prebuilt flash-attn and Megatron wheels from upstream's uv wheelhouse; use the Docker image or Option 3 when you need them. verl 0.9.1 refuses vLLM older than 0.18.0 at import time. Running verl 0.9.1 with vLLM or SGLang releases newer than the pinned ones is unverified (as of 2026-12-01).

## Quick Start: GRPO Training

```bash
# From a verl checkout: build the GSM8K parquet files
python3 examples/data_preprocess/gsm8k.py --local_save_dir ~/data/gsm8k

python3 -m verl.trainer.main_ppo \
    algorithm.adv_estimator=grpo \
    data.train_files=$HOME/data/gsm8k/train.parquet \
    data.val_files=$HOME/data/gsm8k/test.parquet \
    actor_rollout_ref.model.path=Qwen/Qwen2.5-7B \
    actor_rollout_ref.actor.optim.lr=1e-6 \
    actor_rollout_ref.actor.ppo_mini_batch_size=64 \
    actor_rollout_ref.actor.ppo_micro_batch_size_per_gpu=4 \
    actor_rollout_ref.actor.use_kl_loss=True \
    actor_rollout_ref.actor.kl_loss_type=low_var_kl \
    actor_rollout_ref.rollout.name=vllm \
    actor_rollout_ref.rollout.n=8 \
    actor_rollout_ref.rollout.log_prob_micro_batch_size_per_gpu=8 \
    actor_rollout_ref.ref.log_prob_micro_batch_size_per_gpu=8 \
    trainer.logger=console \
    trainer.n_gpus_per_node=8
```

`actor_rollout_ref.rollout.name` has no default. Unless `actor_rollout_ref.actor.use_dynamic_bsz=True`, the actor needs `ppo_micro_batch_size_per_gpu`, and the rollout (plus the reference model, which `use_kl_loss=True` enables) needs `log_prob_micro_batch_size_per_gpu`. The default `trainer.logger` is `["console", "wandb"]`; keep `trainer.logger=console` unless the user opts in to W&B. If the project keeps run records, record the run before launching it.

## Core Architecture

verl uses a **HybridFlow** programming model separating control flow from computation:

```
┌─────────────────────────────────────────────────────────┐
│ Single-Process Controller (Ray)                         │
│ - Orchestrates: rollout → reward → train → sync        │
└─────────────────────┬───────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────┐
│ Multi-Process Workers                                   │
│ ├── ActorRolloutRefWorker (policy + generation)        │
│ ├── Critic worker (value estimation, PPO/GAE only)     │
│ └── RewardManager (model-based or rule-based rewards)  │
└─────────────────────────────────────────────────────────┘
```

The entry point is `python3 -m verl.trainer.main_ppo`. With the default `trainer.use_v1=True` it runs the V1 trainer selected by `trainer.v1.trainer_mode` (`sync` by default, or `colocate_async` / `separate_async`).

---

## Workflow 1: Math Reasoning with GRPO

Use this workflow for training reasoning models on math tasks like GSM8K or MATH.

### Prerequisites Checklist
- [ ] GPU cluster with 8+ GPUs (H100 recommended)
- [ ] Dataset in parquet format with `data_source`, `prompt`, `ability`, `reward_model` (holding `ground_truth`) and `extra_info` columns
- [ ] Base model from HuggingFace Hub

### Step 1: Prepare Dataset

```python
import pandas as pd

data = [
    {
        "data_source": "my_math",  # required; passed to compute_score
        "prompt": [{"role": "user", "content": "What is 15 + 27? Put the final answer in \\boxed{}."}],
        "ability": "math",
        "reward_model": {"style": "rule", "ground_truth": "42"},
        "extra_info": {"split": "train", "index": 0},
    },
    # ... more examples
]
df = pd.DataFrame(data)
df.to_parquet("train.parquet")  # build val.parquet the same way
```

### Step 2: Define Reward Function

verl calls the function once per response, with keyword arguments:

```python
# reward_function.py
import re


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kwargs):
    """Return a float, or a dict with a "score" key (its other keys are logged)."""
    match = re.search(r"\\boxed\{([^}]+)\}", solution_str)
    if match and match.group(1).strip() == str(ground_truth).strip():
        return 1.0
    return 0.0
```

Without `reward.custom_reward_function.path`, verl uses its built-in scorers, chosen by `data_source`, and raises `NotImplementedError` for a source it does not know.

### Step 3: Create Training Config

A custom config file must pull in verl's defaults through the Hydra search path:

```yaml
# config/grpo_math.yaml
hydra:
  searchpath:
    - pkg://verl.trainer.config

defaults:
  - ppo_trainer
  - _self_

algorithm:
  adv_estimator: grpo
  gamma: 1.0
  lam: 1.0

data:
  train_files: /path/to/train.parquet
  val_files: /path/to/val.parquet
  train_batch_size: 256
  max_prompt_length: 512
  max_response_length: 2048

actor_rollout_ref:
  model:
    path: Qwen/Qwen2.5-7B-Instruct
  actor:
    optim:
      lr: 1.0e-6
    use_kl_loss: true
    kl_loss_coef: 0.001
    kl_loss_type: low_var_kl
    ppo_mini_batch_size: 64
    ppo_micro_batch_size_per_gpu: 4
  ref:
    log_prob_micro_batch_size_per_gpu: 8
  rollout:
    name: vllm
    n: 8  # samples per prompt
    temperature: 0.7
    top_p: 0.95
    log_prob_micro_batch_size_per_gpu: 8

reward:
  custom_reward_function:
    path: /path/to/reward_function.py
    name: compute_score

trainer:
  total_epochs: 3
  n_gpus_per_node: 8
  save_freq: 100
  logger: ["console"]  # add "wandb" or "tensorboard" only if the user opts in
```

### Step 4: Launch Training

```bash
python3 -m verl.trainer.main_ppo \
    --config-path="$PWD/config" \
    --config-name=grpo_math \
    trainer.experiment_name=grpo_math_qwen7b
```

`--config-path` must be absolute: Hydra resolves a relative path next to `verl/trainer/main_ppo.py`. If the project keeps run records, record the run before launching it.

### Step 5: Monitor and Validate
- [ ] Watch the console metrics (W&B or TensorBoard only if the user opted in through `trainer.logger`)
- [ ] Verify reward is increasing over steps
- [ ] Run evaluation on held-out test set

---

## Workflow 2: PPO with Critic Model

Use this workflow when you need value-based advantage estimation (GAE).

### Key Differences from GRPO
- Requires separate critic model
- Uses Generalized Advantage Estimation (GAE)
- Better for tasks with dense rewards

### Configuration

Merge these keys into a config file that has the Hydra header from Workflow 1:

```yaml
algorithm:
  adv_estimator: gae  # Use GAE instead of GRPO
  gamma: 0.99
  lam: 0.95

critic:
  model:
    path: Qwen/Qwen2.5-7B-Instruct  # Can be same or different from actor
  ppo_mini_batch_size: 64
  ppo_micro_batch_size_per_gpu: 4

actor_rollout_ref:
  actor:
    use_kl_loss: true
    kl_loss_coef: 0.02
    clip_ratio: 0.2  # PPO clipping
  ref:
    log_prob_micro_batch_size_per_gpu: 8  # use_kl_loss enables the reference model
```

### Launch with Critic

```bash
python3 -m verl.trainer.main_ppo \
    algorithm.adv_estimator=gae \
    data.train_files=$HOME/data/gsm8k/train.parquet \
    data.val_files=$HOME/data/gsm8k/test.parquet \
    actor_rollout_ref.model.path=Qwen/Qwen2.5-7B-Instruct \
    actor_rollout_ref.actor.ppo_micro_batch_size_per_gpu=4 \
    actor_rollout_ref.rollout.name=vllm \
    actor_rollout_ref.rollout.log_prob_micro_batch_size_per_gpu=8 \
    critic.model.path=Qwen/Qwen2.5-7B-Instruct \
    critic.ppo_micro_batch_size_per_gpu=4 \
    trainer.logger=console \
    trainer.n_gpus_per_node=8
```

If the project keeps run records, record the run before launching it.

---

## Workflow 3: Large-Scale Training with Megatron

Use this workflow for models >70B parameters or when you need expert parallelism.

### Prerequisites
- [ ] A Megatron-capable environment: a verl Docker image, or the uv workflow with `--extra vllm --extra megatron` (Megatron-Bridge 0.5.2 and megatron-core; the legacy `mbridge` package is deprecated)
- [ ] No checkpoint conversion: with the default `actor_rollout_ref.actor.megatron.use_mbridge=True`, verl loads Hugging Face checkpoints directly
- [ ] Multi-node cluster with NVLink/InfiniBand

### Configuration for 70B+ Models

Select the Megatron engine with the `model_engine=megatron` override; parallel sizes live under `actor.megatron`, and `ref.megatron.*` defaults to the actor's values:

```yaml
actor_rollout_ref:
  model:
    path: /path/to/hf/model  # Hugging Face checkpoint
  actor:
    megatron:
      tensor_model_parallel_size: 8
      pipeline_model_parallel_size: 2
  rollout:
    name: vllm
    tensor_model_parallel_size: 8
```

### Launch Multi-Node

```bash
# On head node
ray start --head --port=6379

# On worker nodes
ray start --address='head_ip:6379'

# Launch training from the head node
python3 -m verl.trainer.main_ppo \
    model_engine=megatron \
    trainer.nnodes=4 \
    trainer.n_gpus_per_node=8
```

Launch multi-node jobs only within the project's committed compute budget, and if the project keeps run records, record the run before launching it.

---

## Configuration Reference

### Algorithm Selection

| Algorithm | `adv_estimator` | Use Case |
|-----------|-----------------|----------|
| GRPO | `grpo` | Critic-free, math/reasoning |
| PPO/GAE | `gae` | Dense rewards, value estimation |
| REINFORCE++ | `reinforce_plus_plus` | Variance reduction |
| RLOO | `rloo` | Leave-one-out baseline |
| ReMax | `remax` | Maximum reward baseline |
| OPO | `opo` | On-policy RL with an optimal reward baseline |

Other registered estimators in 0.9.1: `reinforce_plus_plus_baseline`, `grpo_passk`, `gpg`, `rloo_vectorized`, `grpo_vectorized`, `optimal_token_baseline`, `tir_optimal_token_baseline`, `gdpo`. DAPO is not an estimator: it runs `adv_estimator=grpo` with `actor_rollout_ref.actor.clip_ratio_high=0.28`, `algorithm.filter_groups.enable=True` and overlong-response reward shaping (see https://verl.readthedocs.io/en/latest/algo/dapo.html and the recipe at https://github.com/verl-project/verl-recipe/tree/main/dapo).

### Key Parameters

```yaml
# Rollout parameters
actor_rollout_ref.rollout.name: vllm         # required: vllm | sglang | trtllm
actor_rollout_ref.rollout.n: 8              # Samples per prompt
actor_rollout_ref.rollout.temperature: 0.7  # Sampling temperature
actor_rollout_ref.rollout.top_p: 0.95       # Nucleus sampling
actor_rollout_ref.rollout.log_prob_micro_batch_size_per_gpu: 8

# Training parameters
actor_rollout_ref.actor.optim.lr: 1e-6      # Learning rate
actor_rollout_ref.actor.ppo_mini_batch_size: 64
actor_rollout_ref.actor.ppo_micro_batch_size_per_gpu: 4
actor_rollout_ref.actor.clip_ratio: 0.2     # PPO clip range

# KL control
actor_rollout_ref.actor.use_kl_loss: true
actor_rollout_ref.actor.kl_loss_coef: 0.001
actor_rollout_ref.actor.kl_loss_type: low_var_kl
algorithm.kl_ctrl.target_kl: 0.1            # only with algorithm.use_kl_in_reward=true and algorithm.kl_ctrl.type=adaptive
```

---

## Common Issues and Solutions

### Issue: OOM During Rollout

**Symptoms**: CUDA out of memory during generation phase

**Solutions**:
```yaml
# Smaller log-prob micro batches
actor_rollout_ref.rollout.log_prob_micro_batch_size_per_gpu: 4

# Give the inference engine less memory (default 0.5)
actor_rollout_ref.rollout.gpu_memory_utilization: 0.4

# Gradient checkpointing (on by default)
actor_rollout_ref.model.enable_gradient_checkpointing: true

# Use FSDP2 with CPU offloading
actor_rollout_ref.actor.strategy: fsdp2
actor_rollout_ref.actor.fsdp_config.offload_policy: true
```

### Issue: Training Instability

**Symptoms**: Loss spikes, reward collapse

**Solutions**:
```yaml
# Reduce learning rate
actor_rollout_ref.actor.optim.lr: 5e-7

# Increase KL penalty
actor_rollout_ref.actor.kl_loss_coef: 0.01

# Gradient clipping (default 1.0)
actor_rollout_ref.actor.optim.clip_grad: 1.0
```

### Issue: Slow Weight Sync

**Symptoms**: Long pauses between rollout and training

**Solutions**:
```bash
# Use FSDP2 for faster resharding
actor_rollout_ref.actor.strategy=fsdp2

# Overlap generation and training on the same GPU pool (V1 async trainer)
trainer.v1.trainer_mode=colocate_async
trainer.v1.colocate_async.num_warmup_batches=1

# Or generate on standalone rollout nodes; weights move over NCCL every parameter_sync_step
# mini-batches, and data.train_batch_size must equal parameter_sync_step x ppo_mini_batch_size
trainer.v1.trainer_mode=separate_async
actor_rollout_ref.rollout.nnodes=2
actor_rollout_ref.rollout.n_gpus_per_node=8
actor_rollout_ref.rollout.checkpoint_engine.backend=nccl
trainer.v1.separate_async.parameter_sync_step=4
```

See https://verl.readthedocs.io/en/latest/advance/v1_async_trainer.html.

### Issue: vLLM Version Mismatch

**Symptoms**: Import errors or generation failures

**Solution**: Use the versions verl pins:
```bash
pip install "verl[vllm]==0.9.1"   # pins vllm==0.24.0 and torch==2.11.0
# verl 0.9.1 rejects vLLM older than 0.18.0; newer vLLM/SGLang releases are unverified with it (as of 2026-12-01)
```

---

## Advanced Topics

### Multi-Turn Tool Calling

Upstream docs: [Multi-turn rollout](https://verl.readthedocs.io/en/latest/sglang_multiturn/multiturn.html) and [Agentic RL training](https://verl.readthedocs.io/en/latest/start/agentic_rl.html). Both vLLM and SGLang serve multi-turn rollouts through the agent loop:

```yaml
actor_rollout_ref:
  rollout:
    name: vllm  # or sglang
    multi_turn:
      tool_config_path: /path/to/tools.yaml
    agent:
      default_agent_loop: tool_agent  # or give each dataset row an "agent_name" column
```

`examples/tutorial/agent_loop_get_started/agent_loop_tutorial.ipynb` in the verl repository walks through a complete tool-agent run.

### Vision-Language Models

```yaml
data:
  image_key: images  # default; each parquet row carries its images
actor_rollout_ref:
  model:
    path: Qwen/Qwen2.5-VL-7B-Instruct
  rollout:
    name: vllm
```

There is no vision switch: a VL model path plus image data is enough (see `examples/data_preprocess/geo3k.py` and `examples/grpo_trainer/run_qwen2_5_vl_7b_fsdp.sh`).

### LoRA Training

```yaml
actor_rollout_ref:
  model:
    lora_rank: 16
    lora_alpha: 32
    target_modules: all-linear  # or a list such as ["q_proj", "v_proj"]
  rollout:
    load_format: safetensors    # required for LoRA
```

These keys are for FSDP/FSDP2. The Megatron backend uses `actor_rollout_ref.model.lora.rank`, `.alpha` and `.target_modules` instead (Megatron-Bridge LoRA; see https://verl.readthedocs.io/en/latest/advance/ppo_lora.html).

---

## Resources

- **Documentation**: https://verl.readthedocs.io/
- **Paper**: https://arxiv.org/abs/2409.19256
- **GitHub**: https://github.com/verl-project/verl
- **Recipes**: https://github.com/verl-project/verl-recipe (DAPO, GSPO, etc.)
- **Community**: Slack at verl-project

Sources: adapted from Orchestra-Research/AI-Research-SKILLs `06-post-training/verl` (MIT); APIs updated to verl 0.9.1 against its source on 2026-12-01.
