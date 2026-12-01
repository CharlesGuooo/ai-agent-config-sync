# verl Troubleshooting Guide

Config keys checked against verl 0.9.1.

## Common Issues and Solutions

### OOM (Out of Memory) Issues

#### Issue: OOM During Rollout

**Symptoms**: CUDA out of memory during generation phase

**Solutions**:

1. **Reduce log prob batch size**:
```yaml
actor_rollout_ref:
  rollout:
    log_prob_micro_batch_size_per_gpu: 4  # Reduce from 8
```

2. **Enable gradient checkpointing** (on by default):
```yaml
actor_rollout_ref:
  model:
    enable_gradient_checkpointing: true
```

3. **Use FSDP2 with CPU offloading**:
```yaml
actor_rollout_ref:
  actor:
    strategy: fsdp2
    fsdp_config:
      offload_policy: true
```

4. **Reduce vLLM memory utilization**:
```yaml
actor_rollout_ref:
  rollout:
    gpu_memory_utilization: 0.4  # Default 0.5
```

#### Issue: OOM During Training

**Symptoms**: CUDA OOM in backward pass

**Solutions**:

1. **Reduce batch sizes**:
```yaml
actor_rollout_ref:
  actor:
    ppo_mini_batch_size: 32  # Reduce from 64
```

2. **Use smaller micro-batches (gradient accumulation)**: there is no `gradient_accumulation_steps` key. Each PPO mini-batch is split into micro-batches of `ppo_micro_batch_size_per_gpu`, and their gradients accumulate:
```yaml
actor_rollout_ref:
  actor:
    ppo_micro_batch_size_per_gpu: 1
    # or pack micro-batches by token count instead:
    # use_dynamic_bsz: true
    # ppo_max_token_len_per_gpu: 8192
```

3. **Mixed precision**: bf16 is already the default through `fsdp_config.dtype`. `fsdp_config.mixed_precision` is an optional dict (`param_dtype`, `reduce_dtype`, `buffer_dtype`), not a string:
```yaml
actor_rollout_ref:
  actor:
    fsdp_config:
      dtype: bfloat16
```

### Training Stability Issues

#### Issue: Training Instability / Loss Spikes

**Symptoms**: Loss spikes, reward collapse, divergence

**Solutions**:

1. **Reduce learning rate**:
```yaml
actor_rollout_ref:
  actor:
    optim:
      lr: 5.0e-7  # Reduce from 1e-6
```

2. **Increase KL penalty**:
```yaml
actor_rollout_ref:
  actor:
    kl_loss_coef: 0.01  # Increase from 0.001
```

3. **Enable gradient clipping** (default 1.0):
```yaml
actor_rollout_ref:
  actor:
    optim:
      clip_grad: 1.0
```

4. **Use smaller PPO clip range**:
```yaml
actor_rollout_ref:
  actor:
    clip_ratio: 0.1  # Reduce from 0.2
```

#### Issue: Policy Collapse (Entropy Drops to Zero)

**Symptoms**: Model outputs become deterministic, entropy approaches zero

**Solutions**:

1. **Increase temperature during rollout**:
```yaml
actor_rollout_ref:
  rollout:
    temperature: 0.9  # Increase from 0.7
```

2. **Add entropy bonus**:
```yaml
actor_rollout_ref:
  actor:
    entropy_coeff: 0.01
```

3. **Reduce KL penalty**:
```yaml
actor_rollout_ref:
  actor:
    kl_loss_coef: 0.0001  # Reduce
```

### Weight Synchronization Issues

#### Issue: Slow Weight Sync

**Symptoms**: Long pauses between rollout and training phases

**Solutions**:

1. **Use FSDP2 for faster resharding**:
```yaml
actor_rollout_ref:
  actor:
    strategy: fsdp2
```

2. **Overlap generation and training** with the V1 async trainer on the same GPU pool:
```yaml
trainer:
  v1:
    trainer_mode: colocate_async
```

3. **Generate on standalone rollout nodes** (`separate_async`). Weights move over NCCL every `parameter_sync_step` PPO mini-batches, and `data.train_batch_size` must equal `parameter_sync_step × actor.ppo_mini_batch_size`:
```bash
trainer.v1.trainer_mode=separate_async \
actor_rollout_ref.rollout.nnodes=2 \
actor_rollout_ref.rollout.n_gpus_per_node=8 \
actor_rollout_ref.rollout.checkpoint_engine.backend=nccl \
data.train_batch_size=64 \
actor_rollout_ref.actor.ppo_mini_batch_size=16 \
trainer.v1.separate_async.parameter_sync_step=4
```

See https://verl.readthedocs.io/en/latest/advance/v1_async_trainer.html.

#### Issue: Weight Sync Timeout

**Symptoms**: Timeouts during weight synchronization

**Solutions**:

1. **Increase the process-group timeout** (seconds, default 600):
```yaml
actor_rollout_ref:
  nccl_timeout: 1800
```

`ray.init()` has no `timeout` argument, and verl calls `ray.init()` itself from `ray_kwargs.ray_init.*`, so set timeouts in the verl config rather than in a `ray.init()` call.

### vLLM Version Issues

#### Issue: vLLM Import Errors or Generation Failures

**Symptoms**: Import errors, generation hangs, incorrect outputs

**Solutions**:

1. **Use the vLLM version verl pins**:
```bash
pip install "verl[vllm]==0.9.1"   # pins vllm==0.24.0 and torch==2.11.0
# verl 0.9.1 rejects vLLM older than 0.18.0; newer vLLM/SGLang releases are unverified with it (as of 2026-12-01)
```

2. **Disable CUDA graphs while debugging**:
```yaml
actor_rollout_ref:
  rollout:
    enforce_eager: true  # Disable CUDA graphs
```

3. **Check CUDA version compatibility**:
```bash
# verl 0.9.1 requires CUDA 12.8+
nvidia-smi  # Check CUDA version
```

### Ray Issues

#### Issue: Ray Cluster Connection Failures

**Symptoms**: Cannot connect to Ray cluster

**Solutions**:

1. **Check Ray head node**:
```bash
ray status
```

2. **Restart Ray cluster**:
```bash
ray stop
ray start --head --port=6379 --num-gpus=8
```

3. **Verify network connectivity**:
```bash
ping head_node_ip
```

#### Issue: Ray Actor OOM

**Symptoms**: Ray actors killed due to OOM

**Solutions**:

1. **Increase Ray object store memory**:
```bash
ray start --head --object-store-memory=10000000000  # 10GB
```

2. **Enable spilling to disk**:
```bash
export RAY_object_spilling_config='{"type":"filesystem","params":{"directory_path":"/tmp/ray_spill"}}'
```

### Multi-Node Issues

Launch multi-node jobs only within the project's committed compute budget.

#### Issue: NCCL Timeout

**Symptoms**: NCCL operations timeout on multi-node

**Solutions**:

1. **Set NCCL environment variables**:
```bash
export NCCL_DEBUG=INFO
export NCCL_SOCKET_IFNAME=eth0
export NCCL_IB_DISABLE=0  # Enable InfiniBand if available
```

2. **Increase the process-group timeout** (seconds, default 600):
```bash
actor_rollout_ref.nccl_timeout=1800
```

3. **Check network interface**:
```bash
ifconfig  # Verify correct interface
```

### Data Issues

#### Issue: Empty Batches

**Symptoms**: Training receives empty batches

**Solutions**:

1. **Verify data format**:
```python
import pandas as pd
df = pd.read_parquet("train.parquet")
print(df.columns)  # Should include 'data_source', 'prompt', 'ability', 'reward_model', 'extra_info'
```

2. **Check data loading**:
```yaml
data:
  train_files: /absolute/path/to/train.parquet  # Use absolute path
```

#### Issue: Tokenization Errors

**Symptoms**: Tokenizer errors, sequence length mismatches

**Solutions**:

1. **Set padding token**:
```python
tokenizer.pad_token = tokenizer.eos_token
```

2. **Verify max length configuration**:
```yaml
data:
  max_prompt_length: 512
  max_response_length: 2048
# Total should not exceed model's max length
```

### Megatron-Specific Issues

#### Issue: Megatron Checkpoint Loading Fails

**Symptoms**: Cannot load Megatron checkpoints

**Solutions**:

1. **Use Megatron-Bridge** (the default), which loads Hugging Face checkpoints directly:
```yaml
actor_rollout_ref:
  actor:
    megatron:
      use_mbridge: true       # Default
      vanilla_mbridge: false  # Default; true selects the deprecated legacy mbridge
```

2. **Convert HuggingFace to Megatron format**, needed only with `actor_rollout_ref.actor.megatron.use_dist_checkpointing=True`:
```bash
python scripts/converter_hf_to_mcore.py \
    --hf_model_path /path/to/hf/model \
    --output_path /path/to/megatron/checkpoint
```

#### Issue: Megatron on AMD GPUs

verl's AMD (ROCm) quick start (`docs/amd_tutorial/amd_quick_start.rst`) lists FSDP, FSDP2 and Megatron as supported trainer backends. If Megatron fails on your ROCm setup, fall back to FSDP:

```yaml
actor_rollout_ref:
  actor:
    strategy: fsdp
```

### Debugging Tips

#### Enable Verbose Logging

```bash
export VERL_LOGGING_LEVEL=DEBUG
export RAY_DEDUP_LOGS=0
```

#### Check GPU Utilization

```bash
watch -n 1 nvidia-smi
```

#### Profile Training

```python
# Add profiling to training loop
import torch.profiler

with torch.profiler.profile(
    activities=[torch.profiler.ProfilerActivity.CPU, torch.profiler.ProfilerActivity.CUDA],
    record_shapes=True,
) as prof:
    trainer.fit()
prof.export_chrome_trace("trace.json")
```

## Resources

- GitHub Issues: https://github.com/verl-project/verl/issues
- Documentation: https://verl.readthedocs.io/
- Community Slack: verl-project
