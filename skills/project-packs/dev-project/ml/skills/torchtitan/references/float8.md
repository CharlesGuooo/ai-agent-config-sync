# Low-Precision Training in TorchTitan (0.4.0)

## Float8 Was Removed

Tensorwise and rowwise Float8 training, the H100 path enabled in earlier releases with `--model.converters="quantize.linear.float8"`, was removed in torchtitan 0.4.0 (pytorch/torchtitan PR #4961, "[Float8] Remove Float8 training support"). To keep H100 Float8 recipes, pin `torchtitan<0.4` and follow that release's documentation; the 0.3.0 release still lists Float8.

torchtitan 0.4.0 provides two low-precision formats, both for Blackwell GPUs:

- **MXFP8** for dense and MoE models
- **NVFP4**, experimental, for dense training

## MXFP8 Requirements

- NVIDIA B200 (SM100) or newer GPUs
- A PyTorch nightly
- A torchao nightly matching your torch build. The 0.4.0 release notes say torchao 0.18 does not include the required kernels; the MXFP8 README still says "0.18.0 or later".

```bash
USE_CPP=0 pip install --pre --upgrade torchao --index-url https://download.pytorch.org/whl/nightly/cu132
```

## Usage

Quantization is applied when the model config is built, through the `converters` argument of `build_model_config()`; each converter swaps config types so the quantized modules are built directly:

```python
from torchtitan.config.transform import MXFP8LinearConverter

model_config = build_model_config(
    "8B",
    parallelism=parallelism,
    converters=[MXFP8LinearConverter.Config(fqns=["layers."])],
)
```

For MoE expert layers, add `MXFP8GroupedLinearConverter.Config(recipe_name="mxfp8_rceil")`; both converters can be combined. `torchtitan_recipes/models/llama3.py` provides `llama3_mxfp8_linear_converter_config()`, and `torchtitan_recipes/models/deepseek_v3.py` has a complete MXFP8 recipe (`deepseek_v3_671b_dist_moe_mxfp8`).

## How MXFP8 Works

- **Block scaling**: one scale per block of 32 elements (1x32 for activations), instead of one scale per tensor (tensorwise) or per row (rowwise)
- **FSDP-managed weights**: FSDP all-gathers a dense weight in BF16, then a post-all-gather hook quantizes it (32x32 scale tiles) into the MXFP8 operands FSDP manages
- **Composability**: works with `torch.compile`, FSDP2/TP/EP/PP and full activation checkpointing; distributed communication stays in high precision

## Performance

The MXFP8 README reports up to 28% speedup over bfloat16 on B200. These are torchtitan's published numbers, not expected results; the gain depends on GEMM sizes.

## Known Limitations

MXFP8 is a prototype with no backward-compatibility guarantees, and it needs a torch nightly.

## Details

https://github.com/pytorch/torchtitan/blob/v0.4.0/torchtitan/quantization/mxfp8/README.md
