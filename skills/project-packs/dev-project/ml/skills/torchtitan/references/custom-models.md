# Adding Custom Models to TorchTitan

This guide explains how to add a new model to TorchTitan 0.4.0 following the established patterns. It summarizes upstream's model guide (`torchtitan/models/README.md`); use `torchtitan/models/llama3` as the reference implementation. 0.4.0 has no `torchtitan.protocols` package, `TrainSpec`, `register_train_spec` or model registry: a model package exports a config builder, and a recipe picks it.

## Directory Structure

New models usually start under `torchtitan/experiments/`; the layout is the same either way.

```
torchtitan/models/your_model/
├── __init__.py            # re-exports the model class, MODEL_FLAVORS and build_model_config
├── model.py               # model class with a nested Config dataclass
├── sharding.py            # declarative sharding for TP/SP/EP (skip if the shared constructors cover it)
├── flavors.py             # MODEL_FLAVORS + build_model_config(flavor, *, parallelism=...)
├── state_dict_adapter.py  # HF <-> torchtitan mapping (optional)
├── pipeline.py            # PP application (optional)
└── README.md

torchtitan_recipes/models/your_model.py   # recipes: functions returning Trainer.Config
```

## Step 1: Define the Model and its Config

Inherit from a base model, for example `Decoder` (`torchtitan/models/common/decoder.py`), which itself inherits `BaseModel` (`torchtitan/models/base/model.py`). The model holds a nested `Config` dataclass that inherits the base model's `Config` and carries all architecture hyperparameters; `__init__` consumes it. This is the shape of `Llama3Model`:

```python
# model.py
from dataclasses import dataclass

from torch import nn

from torchtitan.models.common.decoder import Decoder

from .state_dict_adapter import YourStateDictAdapter


class YourModel(Decoder):
    state_dict_adapter_cls = YourStateDictAdapter  # optional; binds the HF adapter

    @dataclass(kw_only=True, slots=True)
    class Config(Decoder.Config):
        dim: int = 4096
        vocab_size: int = 128256

        def get_nparams_and_flops(self, model: nn.Module, seq_len: int) -> tuple[int, int]:
            """Return (num_params, training FLOPs per token) for throughput metrics."""
            ...

    def __init__(self, config: Config):
        super().__init__(config)
```

**Important guidelines**:
- Write single-device model code (parallelism applied externally)
- Prefer readability over flexibility; share modules between models only for the most common and complicated ones
- Parameter initialization comes from `param_init` (a dict mapping parameter names to init functions) on each sub-config, set in the flavor builder; `init_states()` recurses into submodules on its own
- Override `_init_self_buffers()` for device-aware buffer initialization (e.g. RoPE, MoE)

## Step 2: Declare Sharding

TP, SP, EP and inner-attention SPMD regions are declared, not applied with a runtime `parallelize_module` plan. Put the constructors that return each component's `ShardingConfig` in `sharding.py`, or reuse the shared ones in `torchtitan/models/common/decoder_sharding.py`, `moe/sharding.py` and `vision_encoder_sharding.py` (`token_embedding_sharding_config`, `norm_sharding_config`, `colwise_sharding_config`, `rowwise_sharding_config`, `moe_sharding_config`, ...). Declare mesh axes in outer-to-inner order: `(dp, cp, tp)` for dense parameters and `(dp_replicate, edp_shard, ep)` for MoE expert weights.

## Step 3: Parallelization

`BaseModel.parallelize()` applies declarative model parallelism, activation checkpointing and FSDP/HSDP in order; its keyword arguments include `parallelism`, `activation_remat` and `local_compile_regions`. Override `parallelize()` only when the model needs a different lifecycle order, and `_apply_fsdp()` when it needs a model-specific FSDP structure.

## Step 4: Flavors and the Config Builder

```python
# flavors.py
from torchtitan.config.parallelism import ParallelismConfig

from .model import YourModel


def _8b(attn_backend: str, *, seq_len: int, parallelism: ParallelismConfig) -> YourModel.Config:
    return YourModel.Config(
        max_context_length=seq_len,
        dim=4096,
        vocab_size=128256,
        # tok_embeddings=..., norm=..., output=..., layers=[...]: each sub-config gets its
        # param_init and its sharding_config, built for `parallelism`
    )


MODEL_FLAVORS = {
    "8B": (_8b, 131072),  # (config builder, capability context length)
}


def build_model_config(flavor: str, *, parallelism: ParallelismConfig, seq_len: int | None = None) -> YourModel.Config:
    get_config, max_context_len = MODEL_FLAVORS[flavor]
    return get_config("varlen", seq_len=seq_len or max_context_len, parallelism=parallelism)
```

A model config is built and sharded for one parallelism, because sequence and expert parallelism change the declared layouts. `torchtitan/models/llama3/flavors.py` shows the full builder, including `converters=` for MXFP8.

```python
# __init__.py
from .flavors import build_model_config, MODEL_FLAVORS
from .model import YourModel

__all__ = ["YourModel", "MODEL_FLAVORS", "build_model_config"]
```

## Step 5: State Dict Adapter (Optional)

For HuggingFace checkpoint conversion, implement the `BaseStateDictAdapter` interface. `Llama3StateDictAdapter` subclasses `StateDictAdapter` from the same module, which supplies `__init__(model_config, hf_assets_path)` and shared helpers, and implements `to_hf()` and `from_hf()`:

```python
# state_dict_adapter.py
from torchtitan.models.base.state_dict_adapter import StateDictAdapter


class YourStateDictAdapter(StateDictAdapter):
    def to_hf(self, state_dict: dict, *, to_quantized_layout: bool = False) -> dict:
        """Convert torchtitan state dict to HF format."""
        ...

    def from_hf(self, hf_state_dict: dict, *, is_quantized_layout: bool = False) -> dict:
        """Convert HF state dict to torchtitan format."""
        ...
```

The conversion scripts in `scripts/checkpoint_conversion/` use the adapter on unsharded CPU tensors, and `CheckpointManager` uses it on sharded DTensors to save and load HF checkpoints during training. Bind it to the model with the `state_dict_adapter_cls` class attribute (Step 1).

## Step 6: Training Recipe

Recipes belong in `torchtitan_recipes/models/your_model.py` (or your own package), and test-only configurations in `torchtitan_recipes.tests`. Copy the loss, optimizer and dataloader settings from `torchtitan_recipes/models/llama3.py`:

```python
# torchtitan_recipes/models/your_model.py
from torchtitan.config import TrainingConfig
from torchtitan.config.parallelism import ParallelismConfig
from torchtitan.models.your_model import build_model_config
from torchtitan.trainer import Trainer


def your_model_8b() -> Trainer.Config:
    parallelism = ParallelismConfig(data_parallel_shard_degree=-1, tensor_parallel_degree=1)
    model_config = build_model_config("8B", parallelism=parallelism)
    return Trainer.Config(
        model=model_config,
        parallelism=parallelism,
        training=TrainingConfig(
            max_context_length=model_config.max_context_length,
            steps=1000,
        ),
        # loss=..., optim=..., dataloader=..., checkpointer=... as in llama3.py
    )
```

## Step 7: Run It

There is no registry to update. Select the recipe by module and function name:

```bash
MODULE=torchtitan_recipes.models.your_model CONFIG=your_model_8b ./run_train.sh
```

## Testing

### Numerics Test

Compare output with HuggingFace implementation: load the same checkpoint into both implementations and compare outputs for the same input. This assumes the HF implementation is correct; agreement checks the torchtitan model and the state dict adapter together.

```python
def test_numerics():
    # Load same checkpoint into both implementations
    tt_model = ...  # torchtitan model with the checkpoint loaded
    hf_model = HFYourModel.from_pretrained(...)

    # Compare outputs
    input_ids = torch.randint(0, vocab_size, (1, 128))
    tt_output = tt_model(input_ids)
    hf_output = hf_model(input_ids).logits

    torch.testing.assert_close(tt_output, hf_output, atol=1e-4, rtol=1e-4)
```

### Loss Convergence

Compare loss curves with verified baseline (see `docs/debugging.md#validating-a-distributed-training-technique`).

### Performance Benchmark

Add benchmark config to `docs/benchmarks/` folder.

### CI Tests

Add unit and integration tests (see `tests/`); a model under `torchtitan/experiments/` keeps its tests in its own folder.

## Guiding Principles

1. **Readability over flexibility**: Don't over-abstract
2. **Minimal model changes**: Parallelism applied externally
3. **Clean, minimal codebase**: Reuse existing components where possible
4. **Single-device semantics**: Model code should work on single GPU
