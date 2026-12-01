# Checkpointing in TorchTitan

TorchTitan uses PyTorch Distributed Checkpoint (DCP) for fault-tolerant, interoperable checkpointing. In torchtitan 0.4.0 checkpointing is configured in the recipe through `Trainer.Config.checkpointer`, not on the command line. Every field is listed in `torchtitan/components/checkpointer/base.py` (`BaseCheckpointManager.Config`); `async_mode` is in `dcp.py`.

```python
from torchtitan.components.checkpointer import CheckpointManager
```

## Basic Configuration

```python
checkpointer=CheckpointManager.Config(
    folder="checkpoint",  # relative to Trainer.Config.dump_folder
    interval=500,
),
```

There is no `enable` flag: a non-`None` `checkpointer` turns checkpointing on, and `checkpointer=None`, which the shipped recipes use, turns it off.

## Save Model Only (Smaller Checkpoints)

Exclude optimizer state and training metadata from the final checkpoint. `last_save_model_only=True` is the default; intermediate checkpoints stay complete so training can resume:

```python
checkpointer=CheckpointManager.Config(
    interval=500,
    last_save_model_only=True,
    export_dtype="bfloat16",  # Optional: "float16", "bfloat16" or "float32" (default)
),
```

## Excluding Keys from Loading

Partial checkpoint loading for modified settings:

```python
checkpointer=CheckpointManager.Config(
    exclude_from_loading=["dataloader", "lr_scheduler"],
),
```

0.4.0 has no command-line equivalent; set it in the recipe.

## Creating Seed Checkpoints

Required for Pipeline Parallelism to ensure consistent initialization: initializing on the meta device across many ranks cannot reproduce a single-device initialization. Define a recipe with `create_seed_checkpoint=True` (a `Trainer.Config` field), a non-`None` `checkpointer` and every parallelism degree set to 1, then run it on one device:

```python
from torchtitan.config.parallelism import ParallelismConfig
from torchtitan.models.llama3 import build_model_config


def my_seed_recipe():
    config = my_recipe()  # your training recipe
    config.parallelism = ParallelismConfig(data_parallel_shard_degree=1)  # every degree 1
    config.model = build_model_config("8B", parallelism=config.parallelism)
    config.checkpointer = CheckpointManager.Config(folder="checkpoint")
    config.create_seed_checkpoint = True
    return config
```

```bash
NGPU=1 MODULE=my_recipes CONFIG=my_seed_recipe ./run_train.sh
```

This initializes the model on a single CPU, and the seed loads into any GPU count via DCP resharding.

## Async Checkpointing

Reduce checkpoint overhead with async writes:

```python
checkpointer=CheckpointManager.Config(
    interval=500,
    async_mode="async",  # Options: "disabled" (default), "async", "async_with_pinned_mem"
),
```

## HuggingFace Conversion

### During Training

Save the final checkpoint directly in HuggingFace safetensors format:

```python
checkpointer=CheckpointManager.Config(
    last_save_in_hf=True,
    last_save_model_only=True,
),
```

Load from HuggingFace:

```python
config.hf_assets_path = "./path/to/hf/checkpoint"  # Trainer.Config field
config.checkpointer = CheckpointManager.Config(
    initial_load_in_hf=True,
    # initial_load_path="./path/to/hf/checkpoint",  # overrides hf_assets_path when set
)
```

If `checkpointer.folder` already holds a valid checkpoint, training resumes from it and ignores `initial_load_in_hf` / `initial_load_path`.

### Offline Conversion

Convert without running training:

```bash
# HuggingFace -> TorchTitan
python ./scripts/checkpoint_conversion/convert_from_hf.py \
  <input_dir> <output_dir> \
  --model_name llama3 \
  --model_flavor 8B

# TorchTitan -> HuggingFace
python ./scripts/checkpoint_conversion/convert_to_hf.py \
  <input_dir> <output_dir> \
  --hf_assets_path ./assets/hf/Llama3.1-8B \
  --model_name llama3 \
  --model_flavor 8B
```

`convert_ema_to_hf.py` exports EMA weights; it takes the same arguments plus `--ema_key`.

### Example

```bash
python ./scripts/checkpoint_conversion/convert_from_hf.py \
  ~/.cache/huggingface/hub/models--meta-llama--Meta-Llama-3-8B/snapshots/8cde5ca8380496c9a6cc7ef3a8b46a0372a1d920/ \
  ./initial_load_path/ \
  --model_name llama3 \
  --model_flavor 8B
```

## Converting to Single .pt File

Convert DCP sharded checkpoint to single PyTorch file:

```bash
python -m torch.distributed.checkpoint.format_utils \
  dcp_to_torch \
  torchtitan/outputs/checkpoint/step-1000 \
  checkpoint.pt
```

## Checkpoint Structure

DCP saves sharded checkpoints that can be resharded for different parallelism configurations:

```
checkpoint/
├── step-500/
│   ├── .metadata
│   ├── __0_0.distcp
│   ├── __0_1.distcp
│   └── ...
└── step-1000/
    └── ...
```

## Resume Training

Training auto-resumes from the latest checkpoint in the configured folder. To resume from a specific step, set `load_step` in the recipe or pass `--resume-step` on the command line:

```python
checkpointer=CheckpointManager.Config(load_step=500)  # -1 (default) = latest
```

```bash
MODULE=my_recipes CONFIG=my_recipe ./run_train.sh --resume-step 500
```

## Interoperability with TorchTune

Checkpoints saved with `last_save_model_only=True` can be loaded directly into [torchtune](https://github.com/pytorch/torchtune) for fine-tuning (unverified as of 2026-12-01).

## Full Configuration Example

```python
checkpointer=CheckpointManager.Config(
    folder="checkpoint",
    interval=500,
    load_step=-1,  # -1 = latest, or specify step number
    last_save_model_only=True,
    export_dtype="bfloat16",
    async_mode="async",
    exclude_from_loading=[],
    last_save_in_hf=False,
    initial_load_in_hf=False,
),
# create_seed_checkpoint is a Trainer.Config field, not a checkpointer field
```

## Best Practices

1. **Large models**: Use `async_mode="async"` to overlap checkpoint saves with training
2. **Fine-tuning export**: Keep `last_save_model_only=True` and set `export_dtype="bfloat16"` for smaller files
3. **Pipeline parallelism**: Always create seed checkpoint first
4. **Debugging**: Save frequent checkpoints during development, reduce for production
5. **HF interop**: Use conversion scripts for offline conversion, `last_save_in_hf` / `initial_load_in_hf` for training workflows
