---
name: torchtitan
description: >-
  PyTorch-native LLM pretraining with torchtitan 0.4: Python recipe configs, composable FSDP2,
  tensor, pipeline and context parallelism, MXFP8 on Blackwell, regional torch.compile,
  distributed checkpointing and Hugging Face checkpoint conversion, from 8 to 512+ GPUs. Use when pretraining or continuing pretraining of a
  Llama/DeepSeek/Qwen-style model across many GPUs: "大规模预训练", "4D 并行", "torchtitan 配置".
license: MIT
compatibility: "local-tools — multi-GPU CUDA nodes; torchtitan 0.4.0 with torch 2.15 on Python 3.11+ (torchao nightly only for MXFP8/NVFP4 on Blackwell; pin torchtitan<0.4 for H100 Float8); an HF token from the environment for gated tokenizers"
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  skill-author: Orchestra Research
  last-reviewed: "2026-12-01"
  source: >-
    Adapted from Orchestra-Research/AI-Research-SKILLs `01-model-architecture/torchtitan` (MIT) at 6f8bdc0.
---

# TorchTitan - PyTorch Native Distributed LLM Pretraining

## Quick start

TorchTitan is PyTorch's official platform for large-scale LLM pretraining with composable parallelism (FSDP2, TP, PP, CP, EP), achieving 65%+ speedups over baselines on H100 GPUs (unverified as of 2026-12-01).

**torchtitan 0.4.0 configures runs in Python.** A run is a *recipe*: a function that returns a complete `Trainer.Config`, selected with `--module <importable module> --config <function name>`, or `MODULE=... CONFIG=... ./run_train.sh`. TOML files, `--job.config_file` and `--section.option` flags no longer exist. The only other command-line flags are `--override`, `--comm-backend`, `--output-dir`, `--resume-step` and `--print-config`. Tensorwise and rowwise Float8 training was removed in 0.4.0; MXFP8 and NVFP4 (Blackwell) remain.

**Installation** (Python 3.11+):
```bash
# Stable release (0.4.0 was validated against torch 2.15.0)
pip install "torchtitan==0.4.0" "torch==2.15.0"

# Source checkout pinned to the release (run_train.sh, scripts/ and the recipes live here)
git clone --branch v0.4.0 https://github.com/pytorch/torchtitan
cd torchtitan
pip install -r requirements.txt
```

Tracking `main` instead needs a PyTorch nightly from the official nightly index
(`pip install --pre torch --index-url https://download.pytorch.org/whl/nightly/cu132`); do that only
when a topic needs unreleased features, and record the exact build with the run.

`run_train.sh`, `scripts/` and the bundled test tokenizer live in the repository, so the workflows below run from a checkout. To import `torchtitan_recipes` from outside the repository root, run `pip install -e .` once.

**Smoke test** (Llama 3 debug model, 10 steps, bundled tokenizer, no download):
```bash
NGPU=1 ./run_train.sh
```

**Download tokenizer**: gated repositories need a Hugging Face token. Run `hf auth login` once or export `HF_TOKEN`; never put the token on the command line or in a file.
```bash
python scripts/download_hf_assets.py --repo_id meta-llama/Llama-3.1-8B --assets tokenizer
```

**Start training on 8 GPUs**: derive from the verified `llama3_8b` recipe. It turns TensorBoard on, and TensorBoard and W&B logging are opt-in (`metrics.enable_tensorboard`, `metrics.enable_wandb`), so switch it off unless the user wants it:
```python
# my_recipes.py
from torchtitan_recipes.models.llama3 import llama3_8b


def llama3_8b_local():
    config = llama3_8b()
    config.metrics.enable_tensorboard = False
    return config
```
```bash
MODULE=my_recipes CONFIG=llama3_8b_local ./run_train.sh
```
If the project keeps run records, record the run before launching it.

## Common workflows

### Workflow 1: Pretrain Llama 3.1 8B on single node

Copy this checklist:

```
Single Node Pretraining:
- [ ] Step 1: Download tokenizer
- [ ] Step 2: Write a recipe
- [ ] Step 3: Launch training
- [ ] Step 4: Monitor and checkpoint
```

**Step 1: Download tokenizer**

```bash
# Authenticate with `hf auth login` or HF_TOKEN in the environment first
python scripts/download_hf_assets.py \
  --repo_id meta-llama/Llama-3.1-8B \
  --assets tokenizer
```

The files land in `assets/hf/Llama-3.1-8B`, which is the `hf_assets_path` the `llama3_8b` recipe uses.

**Step 2: Write a recipe**

A recipe is a plain function. Derive it from a verified recipe and change fields:

```python
# my_recipes.py (any importable module)
from torchtitan.components.checkpointer import CheckpointManager
from torchtitan_recipes.models.llama3 import llama3_8b


def llama3_8b_custom():
    config = llama3_8b()                    # flavor "8B", AdamW lr 3e-4, C4 data, 1000 steps
    config.dump_folder = "./outputs"
    config.training.steps = 1000
    config.optim.max_norm = 1.0             # gradient clipping
    config.parallelism.data_parallel_shard_degree = -1  # FSDP over all GPUs (the default)
    config.checkpointer = CheckpointManager.Config(folder="checkpoint", interval=500)
    config.metrics.enable_tensorboard = False  # TensorBoard/W&B logging is opt-in
    return config
```

Where the old TOML keys went:

| Old TOML key | torchtitan 0.4.0 |
|--------------|------------------|
| `[job] dump_folder` | `Trainer.Config.dump_folder` |
| `[model] name`, `flavor` | `model=build_model_config("8B", parallelism=...)` from `torchtitan.models.llama3` |
| `[model] hf_assets_path` | `Trainer.Config.hf_assets_path` |
| `[optimizer] name`, `lr` | `optim=Optim.Config(optimizer=OptimizersContainer.Config(optimizers=[AdamW.Config(pattern=r".*", lr=3e-4)]))` |
| `[lr_scheduler] warmup_steps` | `Optim.Config(lr_scheduler=LRSchedulersContainer.Config(warmup_steps=200))` |
| `[training] max_norm` | `Optim.Config.max_norm` |
| `[training] steps` | `TrainingConfig.steps` |
| `[training] local_batch_size`, `global_batch_size` | token-based: `TrainingConfig.num_tokens_per_microbatch_per_dp_rank`, `num_tokens_per_train_step` |
| `[training] seq_len` | `build_model_config(..., seq_len=...)`; `TrainingConfig.max_context_length` must match |
| `[training] dataset` | `dataloader=GrainDataLoader.Config(dataset=ConcatThenSplitPackingConfig(dataset=DATASETS["c4"]))` |
| `[parallelism] *_degree` | `ParallelismConfig(...)`, same field names |
| `[activation_checkpoint] mode` | `activation_remat=DefaultActivationRematConfig()` (default) or `FullActivationRematConfig()` |
| `[compile] enable`, `components` | model config `local_compile_regions` (Llama 3 default: `["loss", "fused_binary_activation", "rope"]`) |
| `[checkpoint] ...` | `checkpointer=CheckpointManager.Config(...)`; no `enable`, `None` disables |
| `[quantize.linear.float8]` | removed in 0.4.0; MXFP8 converters on Blackwell instead |

**Step 3: Launch training**

```bash
# 8 GPUs on single node, from the torchtitan checkout
MODULE=my_recipes CONFIG=llama3_8b_custom ./run_train.sh

# Or explicitly with torchrun (what run_train.sh runs)
torchrun --nproc_per_node=8 --rdzv_backend c10d --rdzv_endpoint="localhost:0" \
  -m torchtitan.train --module my_recipes --config llama3_8b_custom
```

Before a real launch, `python -m torchtitan.train --module my_recipes --config llama3_8b_custom --print-config` prints the resolved config and exits. `NGPU=8 COMM_BACKEND=fake MODULE=my_recipes CONFIG=llama3_8b_custom ./run_train.sh` dry-runs the layout with fake process groups on one GPU. If the project keeps run records, record the run before launching it.

**Step 4: Monitor and checkpoint**

Metrics print to the console. With `config.metrics.enable_tensorboard = True` (opt-in), TensorBoard logs are saved to `<dump_folder>/tb/<timestamp>`:
```bash
tensorboard --logdir ./outputs/tb
```

Checkpoints go to `<dump_folder>/<checkpointer.folder>`.

### Workflow 2: Multi-node training with SLURM

```
Multi-Node Training:
- [ ] Step 1: Configure parallelism for scale
- [ ] Step 2: Set up SLURM script
- [ ] Step 3: Submit job
- [ ] Step 4: Resume from checkpoint
```

**Step 1: Configure parallelism for scale**

For 70B model on 256 GPUs (32 nodes), derive from the verified `llama3_70b` recipe (TP 8, full activation recomputation):
```python
# my_recipes.py
from torchtitan.components.checkpointer import CheckpointManager
from torchtitan_recipes.models.llama3 import llama3_70b


def llama3_70b_256gpu():
    config = llama3_70b()                               # ParallelismConfig(tensor_parallel_degree=8)
    config.parallelism.data_parallel_shard_degree = 32  # FSDP across 32 nodes, TP within a node
    config.checkpointer = CheckpointManager.Config(interval=500)
    config.metrics.enable_tensorboard = False
    return config
```

The product of the parallelism degrees must equal the GPU count. Changing TP or FSDP degrees is an attribute change; a recipe that changes sequence or expert parallelism must rebuild the model config with `build_model_config(..., parallelism=...)`.

**Step 2: Set up SLURM script**

Adapted from upstream `scripts/multinode_trainer.slurm`, which also sets cluster-specific NCCL/EFA variables:
```bash
#!/bin/bash
#SBATCH --job-name=llama70b
#SBATCH --nodes=32
#SBATCH --ntasks=32
#SBATCH --gpus-per-task=8

nodes=( $( scontrol show hostnames $SLURM_JOB_NODELIST ) )
head_node=${nodes[0]}
head_node_ip=$(srun --nodes=1 --ntasks=1 -w "$head_node" hostname --ip-address)

srun torchrun --nnodes 32 --nproc_per_node 8 --rdzv_id 101 --rdzv_backend c10d \
  --rdzv_endpoint "$head_node_ip:29500" \
  -m torchtitan.train --module my_recipes --config llama3_70b_256gpu
```

**Step 3: Submit job**

Submit multi-node jobs only within the project's committed compute budget. If the project keeps run records, record the run before submitting.
```bash
sbatch multinode_trainer.slurm
```

**Step 4: Resume from checkpoint**

With a `checkpointer` configured, training auto-resumes from the latest checkpoint in the configured folder. To load a specific step, pass `--resume-step N` or set `CheckpointManager.Config(load_step=N)`.

### Workflow 3: Low-precision training (MXFP8 on Blackwell)

Tensorwise and rowwise Float8 training, the H100 path in earlier releases, was removed in torchtitan 0.4.0. To keep H100 Float8 recipes, pin `torchtitan<0.4` and follow that release's docs. 0.4.0 ships MXFP8 (dense and MoE) and experimental NVFP4, both for Blackwell GPUs.

```
MXFP8 Training:
- [ ] Step 1: Install a torchao nightly
- [ ] Step 2: Add an MXFP8 converter to the model config
- [ ] Step 3: Launch
```

**Step 1: Install a torchao nightly** matching your torch build. The 0.4.0 release notes say torchao 0.18 does not include the required kernels:
```bash
USE_CPP=0 pip install --pre --upgrade torchao --index-url https://download.pytorch.org/whl/nightly/cu132
```

**Step 2: Add an MXFP8 converter**
```python
# my_recipes.py
from torchtitan.models.llama3 import build_model_config
from torchtitan_recipes.models.llama3 import llama3_8b, llama3_mxfp8_linear_converter_config


def llama3_8b_mxfp8():
    config = llama3_8b()
    config.model = build_model_config(
        "8B",
        parallelism=config.parallelism,
        converters=[llama3_mxfp8_linear_converter_config()],
    )
    config.metrics.enable_tensorboard = False
    return config
```

**Step 3: Launch** on B200-class GPUs with `MODULE=my_recipes CONFIG=llama3_8b_mxfp8 ./run_train.sh`. If the project keeps run records, record the run before launching it. See [references/float8.md](references/float8.md).

### Workflow 4: 4D parallelism for 405B models

```
4D Parallelism (FSDP + TP + PP + CP):
- [ ] Step 1: Create seed checkpoint
- [ ] Step 2: Configure 4D parallelism
- [ ] Step 3: Launch on 512 GPUs
```

There is no shipped 405B recipe; the recipe below is an untested sketch (unverified as of 2026-12-01).

**Step 1: Create seed checkpoint**

Required for consistent initialization across PP stages: initializing on the meta device across many ranks cannot reproduce a single-device initialization. A seed recipe sets `create_seed_checkpoint=True`, a non-`None` `checkpointer` and every parallelism degree to 1; run it on one device:
```python
# my_recipes.py (llama3_405b_4d is the Step 2 recipe)
from torchtitan.components.checkpointer import CheckpointManager
from torchtitan.config.parallelism import ParallelismConfig
from torchtitan.models.llama3 import build_model_config


def llama3_405b_seed():
    config = llama3_405b_4d()
    parallelism = ParallelismConfig(data_parallel_shard_degree=1)  # all other degrees default to 1
    config.parallelism = parallelism
    config.model = build_model_config("405B", parallelism=parallelism)
    config.checkpointer = CheckpointManager.Config(folder="checkpoint")
    config.create_seed_checkpoint = True
    return config
```
```bash
NGPU=1 MODULE=my_recipes CONFIG=llama3_405b_seed ./run_train.sh
```

**Step 2: Configure 4D parallelism**

```python
from torchtitan.components.checkpointer import CheckpointManager
from torchtitan.config.parallelism import ParallelismConfig
from torchtitan.distributed.activation_remat import FullActivationRematConfig
from torchtitan.models.llama3 import build_model_config
from torchtitan_recipes.models.llama3 import llama3_70b


def llama3_405b_4d():
    parallelism = ParallelismConfig(
        data_parallel_shard_degree=8,  # FSDP
        tensor_parallel_degree=8,      # TP within node
        pipeline_parallel_degree=8,    # PP across nodes
        context_parallel_degree=1,     # CP for long sequences
    )
    config = llama3_70b()              # reuse its loss, optimizer and data settings
    config.hf_assets_path = "./assets/hf/Llama-3.1-405B"
    config.parallelism = parallelism
    config.model = build_model_config("405B", parallelism=parallelism)
    config.activation_remat = FullActivationRematConfig()
    config.checkpointer = CheckpointManager.Config(interval=500)
    config.metrics.enable_tensorboard = False
    return config
```

Set `parallelism.num_pp_microbatches` and `parallelism.pipeline_parallel_schedule` (default `"1F1B"`) to suit your batch.

**Step 3: Launch on 512 GPUs**

Launch only within the project's committed compute budget. If the project keeps run records, record the run before launching it.
```bash
# 64 nodes x 8 GPUs = 512 GPUs, inside the SLURM script from Workflow 2
srun torchrun --nnodes 64 --nproc_per_node 8 --rdzv_id 101 --rdzv_backend c10d \
  --rdzv_endpoint "$head_node_ip:29500" \
  -m torchtitan.train --module my_recipes --config llama3_405b_4d
```

## When to use vs alternatives

**Use TorchTitan when:**
- Pretraining LLMs from scratch (8B to 405B+)
- Need PyTorch-native solution without third-party dependencies
- Require composable 4D parallelism (FSDP2, TP, PP, CP)
- Training on Blackwell GPUs with MXFP8 support
- Want interoperable checkpoints with Hugging Face (safetensors load/save) and torchtune (torchtune interop unverified as of 2026-12-01)

**Use alternatives instead:**
- **Megatron-LM**: Maximum performance for NVIDIA-only deployments
- **DeepSpeed**: Broader ZeRO optimization ecosystem, inference support
- **Axolotl/TRL**: Fine-tuning rather than pretraining
- **LitGPT**: Educational, smaller-scale training

## Common issues

**Issue: Out of memory on large models**

Recompute all activations and shrink the per-rank microbatch:
```python
from torchtitan.distributed.activation_remat import FullActivationRematConfig

config.activation_remat = FullActivationRematConfig()  # default: DefaultActivationRematConfig()
config.training.num_tokens_per_microbatch_per_dp_rank = 8192
```

To shorten the context, rebuild the model with `build_model_config(..., seq_len=...)` and set `config.training.max_context_length` to the same value; validation rejects a mismatch.

Or use gradient accumulation: `config.training.num_tokens_per_train_step` counts the global token slots per optimizer step, across data-parallel ranks, pipeline microbatches and accumulation steps. Set it to a multiple of `num_tokens_per_microbatch_per_dp_rank` × the data-parallel degree.

**Issue: TP causes high memory with async collectives**

Set environment variable:
```bash
export TORCH_NCCL_AVOID_RECORD_STREAMS=1
```

**Issue: Low-precision training not faster**

Float8 is gone in 0.4.0. MXFP8 needs B200-class GPUs and helps only when most GEMMs are large; see [references/float8.md](references/float8.md).

**Issue: Checkpoint loading fails after parallelism change**

DCP reshards at load time, so a checkpoint saved with one layout loads into another without conversion. To export a single `.pt` file:
```bash
python -m torch.distributed.checkpoint.format_utils \
  dcp_to_torch outputs/checkpoint/step-1000 checkpoint.pt
```

**Issue: Pipeline parallelism initialization**

Create seed checkpoint first (see Workflow 4, Step 1).

## Supported models

From the torchtitan 0.4.0 README:

| Model | Sizes | Verified recipes |
|-------|-------|------------------|
| Llama 3 | 1B – 405B | `llama3_8b`, `llama3_70b` |
| Qwen3 | 0.6B – 32B dense; 30B-A3B, 235B-A22B MoE | `qwen3_14b` |
| Qwen3.5 / 3.6 / 3.8 | 0.8B – 397B-A17B; 2.4T-A95B (3.8) | |
| DeepSeek V3 | 16B, 236B, 671B | `deepseek_v3_671b` |
| DeepSeek V4 | Flash, Pro | |
| gpt-oss | 20B, 120B | |
| Kimi K2.7 | Moonlight-16B-A3B, Kimi-VL-A3B, K2.5 | |
| Kimi K3 | K3 | |
| Muse Glimmer | 30B | `muse_glimmer_30b` |
| Muse-Spark-Open | 816B-A42B | `muse_spark_816b_a42b` |
| FLUX | dev, schnell | `flux_dev`, `flux_schnell` |

Every model has debug configurations exercised in CI; verified recipes have been run in training, convergence or performance workflows. Llama 4 is no longer in the tree.

## Performance benchmarks (H100)

torchtitan's published numbers from `docs/benchmarks/llama3_h100_202412_torchtitan.md` (end of 2024, H100 hosts). They are not expected results for 0.4.0:

| Model | GPUs | Parallelism | TPS/GPU | Techniques |
|-------|------|-------------|---------|------------|
| Llama 3.1 8B | 8 | FSDP | 5,762 | Baseline |
| Llama 3.1 8B | 8 | FSDP | 6,667 | + torch.compile |

The same document's other headline rows used Float8, which 0.4.0 removed, so they are not reproducible on 0.4: 8B FSDP + compile + Float8 (8,532), 70B 2D + AsyncTP (876) and 405B 3D Interleaved 1F1B (128).

## Advanced topics

**FSDP2 configuration**: See [references/fsdp.md](references/fsdp.md) for detailed FSDP2 vs FSDP1 comparison and ZeRO equivalents.

**Low-precision training**: See [references/float8.md](references/float8.md) for MXFP8 on Blackwell (Float8 was removed in 0.4.0).

**Checkpointing**: See [references/checkpoint.md](references/checkpoint.md) for HuggingFace conversion and async checkpointing.

**Adding custom models**: See [references/custom-models.md](references/custom-models.md) for the BaseModel, flavors and sharding layout.

**Configuration guide**: https://github.com/pytorch/torchtitan/blob/v0.4.0/torchtitan/config/README.md

## Resources

- GitHub: https://github.com/pytorch/torchtitan
- Paper: https://arxiv.org/abs/2410.06511
- ICLR 2025: https://iclr.cc/virtual/2025/poster/29620
- PyTorch Forum: https://discuss.pytorch.org/c/distributed/torchtitan/44

Sources: adapted from Orchestra-Research/AI-Research-SKILLs `01-model-architecture/torchtitan` (MIT); APIs updated to torchtitan 0.4.0 against its source on 2026-12-01.
