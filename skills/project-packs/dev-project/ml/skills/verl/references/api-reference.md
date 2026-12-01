# verl API Reference

Checked against verl 0.9.1. The flattened `verl/trainer/config/_generated_ppo_trainer.yaml` lists every config key and its default.

## Entry Point

`python3 -m verl.trainer.main_ppo` composes `verl/trainer/config/ppo_trainer.yaml` with Hydra. With the default `trainer.use_v1=True` it runs the V1 trainer selected by `trainer.v1.trainer_mode`: `sync` (default), `colocate_async` or `separate_async` (classes `PPOTrainerSync`, `PPOTrainerColocateAsync`, `PPOTrainerSeparateAsync` in `verl.trainer.ppo.v1`). `trainer.use_v1=False` selects the deprecated legacy runner (`verl/trainer/main_ppo_v0.py`), which drives `RayPPOTrainer`.

## Core Classes

### RayPPOTrainer

The legacy (v0) controller for the training loop. It manages resource allocation and coordinates worker groups.

```python
from verl.single_controller.ray import RayWorkerGroup
from verl.trainer.ppo.ray_trainer import RayPPOTrainer

trainer = RayPPOTrainer(
    config=config,
    tokenizer=tokenizer,
    processor=processor,                      # multimodal processor or None
    role_worker_mapping=role_worker_mapping,  # {Role: ray.remote(worker_cls)}
    resource_pool_manager=resource_pool_manager,
    ray_worker_group_cls=RayWorkerGroup,
    train_dataset=train_dataset,
    val_dataset=val_dataset,
    collate_fn=collate_fn,
    train_sampler=train_sampler,
)
trainer.init_workers()
trainer.fit()
```

### ResourcePoolManager

Maps roles to Ray resource pools (one placement group per pool).

```python
from verl.single_controller.ray import ResourcePoolManager
from verl.trainer.ppo.utils import Role

resource_pool_manager = ResourcePoolManager(
    resource_pool_spec={"global_pool": [8] * nnodes},  # GPUs per node in each pool
    mapping={Role.ActorRollout: "global_pool", Role.Critic: "global_pool"},
)
```

### RayWorkerGroup

Abstraction for distributed method execution. Spawns Ray actors on a resource pool and dispatches method calls.

```python
import ray
from verl.single_controller.ray import RayClassWithInitArgs, RayResourcePool, RayWorkerGroup

pool = RayResourcePool(process_on_nodes=[8], use_gpu=True)
worker_group = RayWorkerGroup(
    resource_pool=pool,
    ray_cls_with_init=RayClassWithInitArgs(cls=ray.remote(MyWorker), config=config),
)
```

### ActorRolloutRefWorker

Worker class implementing policy training, generation, and reference model computations. Manages hybrid engine mode switching. It lives in `verl.workers.engine_workers`.

```python
# Typically configured via YAML, not instantiated directly
# See configuration section below
```

### RolloutReplica

Interface for inference backends. The registered backends in 0.9.1 are vLLM, SGLang and TensorRT-LLM.

```python
from verl.workers.rollout import RolloutReplica
```

```yaml
# Backend selection via config
actor_rollout_ref:
  rollout:
    name: vllm  # or: sglang, trtllm
```

## Configuration Schema

### PPO Configuration (`verl/trainer/config/ppo_trainer.yaml`)

```yaml
# Data configuration
data:
  train_files: /path/to/train.parquet
  val_files: /path/to/val.parquet
  train_batch_size: 256        # Global batch size of prompts
  max_prompt_length: 512
  max_response_length: 2048

# Algorithm configuration
algorithm:
  adv_estimator: gae           # gae, grpo, rloo, reinforce_plus_plus, ...
  gamma: 0.99                  # Discount factor
  lam: 0.95                    # GAE lambda
  use_kl_in_reward: false      # Add KL term to reward

# Actor configuration
actor_rollout_ref:
  model:
    path: Qwen/Qwen2.5-7B-Instruct
    enable_gradient_checkpointing: true
  actor:
    strategy: fsdp             # fsdp or fsdp2 (Megatron: launch with model_engine=megatron)
    optim:
      lr: 1.0e-6               # Learning rate
      clip_grad: 1.0           # Gradient clipping
    ppo_mini_batch_size: 64    # Mini-batch for actor updates
    ppo_micro_batch_size_per_gpu: 4  # Required unless use_dynamic_bsz is true
    ppo_epochs: 1              # Number of actor update epochs
    clip_ratio: 0.2            # PPO clip range
    use_kl_loss: true          # Use KL loss in actor
    kl_loss_coef: 0.001        # KL loss coefficient
    kl_loss_type: low_var_kl   # kl (k1), abs, mse (k2), low_var_kl (k3), full
    loss_agg_mode: token-mean  # token-mean, token-sum, seq-mean-token-sum, seq-mean-token-mean, seq-mean-token-sum-norm
  ref:
    log_prob_micro_batch_size_per_gpu: 8  # Needed when a reference model is used
  rollout:
    name: vllm                 # Required: vllm, sglang or trtllm
    n: 8                       # Samples per prompt
    temperature: 0.7
    top_p: 0.95
    log_prob_micro_batch_size_per_gpu: 8

# Critic configuration (PPO only)
critic:
  model:
    path: Qwen/Qwen2.5-7B-Instruct
  ppo_mini_batch_size: 64
  ppo_micro_batch_size_per_gpu: 4
  ppo_epochs: 1                # Defaults to actor epochs

# Trainer configuration
trainer:
  total_epochs: 3
  n_gpus_per_node: 8
  nnodes: 1
  save_freq: 100
  experiment_name: my_experiment
  logger: ["console"]          # default is ["console", "wandb"]; keep W&B opt-in
```

`actor.grad_clip` is still declared in the actor config, but the 0.9.1 FSDP engine reads `actor.optim.clip_grad`. The plain `*_micro_batch_size` keys are deprecated; setting both a plain key and its `*_per_gpu` twin raises an error.

### GRPO Configuration (`docs/algo/grpo.md`)

```yaml
algorithm:
  adv_estimator: grpo          # Enable GRPO
  gamma: 1.0
  lam: 1.0

actor_rollout_ref:
  rollout:
    n: 8                       # Must be > 1 for GRPO
  actor:
    use_kl_loss: true          # The docs recommend true for GRPO (false for Dr. GRPO)
    kl_loss_coef: 0.001
    kl_loss_type: low_var_kl   # or: kl (k1), abs, mse (k2), full; a "+" suffix (e.g. k3+) uses a straight-through k2 gradient
    loss_agg_mode: token-mean
```

### Multi-Turn Configuration (`verl/trainer/config/rollout/rollout.yaml`)

```yaml
actor_rollout_ref:
  rollout:
    name: vllm                 # vllm or sglang; both serve multi-turn through the agent loop
    multi_turn:
      enable: true             # read by the legacy and fully-async trainers
      tool_config_path: /path/to/tools.yaml
      max_assistant_turns: null
      max_user_turns: null
    agent:
      default_agent_loop: tool_agent  # default single_turn_agent; or set an "agent_name" column per row
```

0.9.1 has no `interaction_config_path` key. Docs: https://verl.readthedocs.io/en/latest/sglang_multiturn/multiturn.html and https://verl.readthedocs.io/en/latest/start/agentic_rl.html.

## Reward Functions

### Reward Configuration (`reward:` section)

```yaml
reward:
  # Model-based reward, served by an inference engine
  reward_model:
    enable: true
    model_path: OpenRLHF/Llama-3-8b-rm-700k
    rollout:
      name: vllm               # Required when the reward model is enabled

  # Custom function-based reward
  custom_reward_function:
    path: /path/to/reward.py
    name: compute_score        # Function name, default: compute_score
```

Older releases used top-level `reward_model.*` and `custom_reward_function.*` keys. In 0.9.1 they remain only as empty placeholders: `main_ppo` reads `reward.*`, and only the fully-async entry point migrates the old keys.

### Custom Reward Function Signature

```python
# reward.py
def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kwargs):
    """
    Score one response. verl calls this once per response with keyword arguments.

    Args:
        data_source: The row's data_source column
        solution_str: The decoded response
        ground_truth: reward_model["ground_truth"] from the row
        extra_info: The row's extra_info dict (verl adds keys such as num_turns)
        **kwargs: Extra arguments, e.g. reward-model router handles when a reward model is enabled

    Returns:
        A float, or a dict with a "score" key (the other keys are logged)
    """
    return 1.0 if correct(solution_str, ground_truth) else 0.0
```

## Backend-Specific Configuration

### FSDP Configuration

```yaml
actor_rollout_ref:
  actor:
    strategy: fsdp
    fsdp_config:
      param_offload: false
      optimizer_offload: false
      fsdp_size: -1            # FSDP group size; -1 = all GPUs
      dtype: bfloat16          # Mixed-precision param dtype (default)
```

There is no `sharding_strategy` key. `fsdp_config.mixed_precision` is an optional dict (`param_dtype`, `reduce_dtype`, `buffer_dtype`), not a string.

### FSDP2 Configuration

```yaml
actor_rollout_ref:
  actor:
    strategy: fsdp2
    fsdp_config:
      offload_policy: true     # FSDP2 CPUOffloadPolicy: params, grads and optimizer state on CPU
      reshard_after_forward: true
```

### Megatron Configuration

```yaml
# Select the engine with the command-line override: model_engine=megatron
actor_rollout_ref:
  actor:
    megatron:
      tensor_model_parallel_size: 8
      pipeline_model_parallel_size: 2
      use_mbridge: true        # Default: Megatron-Bridge loads Hugging Face checkpoints directly
      vanilla_mbridge: false   # Default; true selects the deprecated legacy mbridge
```

### vLLM Rollout Configuration

```yaml
actor_rollout_ref:
  rollout:
    name: vllm
    tensor_model_parallel_size: 2
    gpu_memory_utilization: 0.9
    max_num_seqs: 256
    enforce_eager: false
```

### SGLang Rollout Configuration

```yaml
actor_rollout_ref:
  rollout:
    name: sglang
    tensor_model_parallel_size: 2
    gpu_memory_utilization: 0.8
    max_model_len: 8192
```

Both engines use the same rollout keys; engine-specific options go under `engine_kwargs.vllm` or `engine_kwargs.sglang`.

## Algorithm Reference

| Algorithm | `adv_estimator` | Requires Critic | Best For |
|-----------|-----------------|-----------------|----------|
| PPO | `gae` | Yes | Dense rewards, value estimation |
| GRPO | `grpo` | No | Sparse rewards, math/reasoning |
| RLOO | `rloo` | No | Leave-one-out baseline |
| REINFORCE++ | `reinforce_plus_plus` | No | Variance reduction |

DAPO has no estimator of its own: it runs `adv_estimator=grpo` with `actor_rollout_ref.actor.clip_ratio_high=0.28`, `algorithm.filter_groups.enable=True` and overlong-response reward shaping (`docs/algo/dapo.md`; recipe at https://github.com/verl-project/verl-recipe/tree/main/dapo). Other registered estimators: `reinforce_plus_plus_baseline`, `remax`, `opo`, `grpo_passk`, `gpg`, `rloo_vectorized`, `grpo_vectorized`, `optimal_token_baseline`, `tir_optimal_token_baseline`, `gdpo`.

## Vision-Language Model Support

```yaml
data:
  image_key: images            # Default; each parquet row carries its images
actor_rollout_ref:
  model:
    path: Qwen/Qwen2.5-VL-7B-Instruct
  rollout:
    name: vllm
    max_model_len: 32768
```

## LoRA Configuration

```yaml
actor_rollout_ref:
  model:
    lora_rank: 16
    lora_alpha: 32
    target_modules: ["q_proj", "v_proj", "k_proj", "o_proj"]  # or all-linear
  rollout:
    load_format: safetensors   # Required for LoRA
```

These keys apply to FSDP/FSDP2. The Megatron backend uses `actor_rollout_ref.model.lora.rank`, `.alpha` and `.target_modules` (Megatron module names such as `linear_qkv`).

## Resources

- Documentation: https://verl.readthedocs.io/
- GitHub: https://github.com/verl-project/verl
- Paper: https://arxiv.org/abs/2409.19256 (HybridFlow)
