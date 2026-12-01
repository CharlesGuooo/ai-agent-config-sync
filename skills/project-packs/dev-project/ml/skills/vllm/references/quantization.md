# Quantization Guide

## Contents
- Quantization methods comparison
- AWQ setup and usage
- GPTQ setup and usage
- FP8 quantization (Ada/Hopper/Blackwell)
- Model preparation
- Accuracy vs compression trade-offs

## Quantization methods comparison

Accuracy-loss and speed figures in this guide: (unverified as of 2026-12-01)

| Method | Compression | Accuracy Loss | Speed | Best For |
|--------|-------------|---------------|-------|----------|
| **AWQ** | 4-bit (75%) | <1% | Fast | 70B models, production |
| **GPTQ** | 4-bit (75%) | 1-2% | Fast | Wide model support |
| **FP8** | 8-bit (50%) | <0.5% | Fastest | GPUs with compute capability 8.9+ (Ada, Hopper, Blackwell) |

SqueezeLLM is not a quantization method in vLLM 0.34, so it is no longer listed.

**Recommendation**:
- **Production**: Use AWQ for 70B models
- **Ada/Hopper/Blackwell GPUs**: Use FP8 for best speed
- **Maximum compatibility**: Use GPTQ

## AWQ setup and usage

**AWQ** (Activation-aware Weight Quantization) achieves best accuracy at 4-bit.

**Step 1: Find pre-quantized model**

Search HuggingFace for AWQ models:
```bash
# Example: TheBloke/Llama-2-70B-AWQ
# Example: TheBloke/Mixtral-8x7B-Instruct-v0.1-AWQ
```

**Step 2: Launch with AWQ**

```bash
vllm serve TheBloke/Llama-2-70B-AWQ \
  --host 127.0.0.1 \
  --quantization awq \
  --tensor-parallel-size 1 \
  --gpu-memory-utilization 0.95
```

`--quantization awq` needs an AWQ checkpoint (its `quant_config.json` or `quantize_config.json`);
on an unquantized checkpoint vLLM stops with "Cannot find the config file for awq".

**Memory savings** (unverified as of 2026-12-01):
```
Llama 2 70B fp16: 140GB VRAM (4x A100 needed)
Llama 2 70B AWQ: 35GB VRAM (1x A100 40GB)
= 4x memory reduction
```

**Step 3: Verify performance**

Test that outputs are acceptable:
```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8000/v1", api_key="EMPTY")

# Test complex reasoning
response = client.chat.completions.create(
    model="TheBloke/Llama-2-70B-AWQ",
    messages=[{"role": "user", "content": "Explain quantum entanglement"}]
)

print(response.choices[0].message.content)
# Verify quality matches your requirements
```

**Quantize your own model** (requires GPU with 80GB+ VRAM):

AutoAWQ is deprecated; the vLLM 0.34 docs point to the AWQ examples in llm-compressor
(https://github.com/vllm-project/llm-compressor/tree/main/examples/awq). The AutoAWQ snippet below
is kept for reference (unverified as of 2026-12-01).

```python
from awq import AutoAWQForCausalLM
from transformers import AutoTokenizer

model_path = "meta-llama/Llama-2-70b-hf"
quant_path = "llama-2-70b-awq"

# Load model
model = AutoAWQForCausalLM.from_pretrained(model_path)
tokenizer = AutoTokenizer.from_pretrained(model_path)

# Quantize
quant_config = {"zero_point": True, "q_group_size": 128, "w_bit": 4}
model.quantize(tokenizer, quant_config=quant_config)

# Save
model.save_quantized(quant_path)
tokenizer.save_pretrained(quant_path)
```

## GPTQ setup and usage

**GPTQ** has widest model support and good compression.

**Step 1: Find GPTQ model**

```bash
# Example: TheBloke/Llama-2-13B-GPTQ
# Example: TheBloke/CodeLlama-34B-GPTQ
```

**Step 2: Launch with GPTQ**

```bash
vllm serve TheBloke/Llama-2-13B-GPTQ \
  --host 127.0.0.1 \
  --quantization gptq \
  --dtype float16
```

**GPTQ configuration options**: activation ordering (`desc_act`) and group size are read from the
checkpoint's `quantize_config.json`; vLLM has no `--gptq-act-order` flag.

**Quantize your own model**:

The vLLM 0.34 docs use GPTQModel (`pip install -U gptqmodel --no-build-isolation -v`) rather than
AutoGPTQ. The AutoGPTQ snippet below is kept for reference (unverified as of 2026-12-01).

```python
from auto_gptq import AutoGPTQForCausalLM, BaseQuantizeConfig
from transformers import AutoTokenizer

model_name = "meta-llama/Llama-2-13b-hf"
quantized_name = "llama-2-13b-gptq"

# Quantization settings (must be defined before the model is loaded)
quantize_config = BaseQuantizeConfig(
    bits=4,
    group_size=128,
    desc_act=True
)

# Load model
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoGPTQForCausalLM.from_pretrained(model_name, quantize_config)

# Prepare calibration data
calib_data = [...]  # List of sample texts

# Quantize
model.quantize(calib_data)

# Save
model.save_quantized(quantized_name)
```

## FP8 quantization (Ada/Hopper/Blackwell)

**FP8** (8-bit floating point) offers best speed on GPUs with native FP8 support, with minimal accuracy loss.

**Requirements** (vLLM 0.34 docs):
- FP8 compute (W8A8): NVIDIA compute capability 8.9+ (Ada Lovelace, Hopper, Blackwell)
- Turing and Ampere GPUs run FP8 checkpoints weight-only (W8A16) through Marlin kernels
- CUDA 12.3+ (12.8 recommended) (unverified as of 2026-12-01)

**Step 1: Enable FP8**

```bash
# Online FP8 for a BF16/FP16 checkpoint; plain "fp8" is deprecated for this in vLLM 0.34
vllm serve meta-llama/Llama-3.1-70B-Instruct \
  --host 127.0.0.1 \
  --quantization fp8_per_tensor \
  --tensor-parallel-size 2
```

**Performance gains on H100** (unverified as of 2026-12-01):
```
fp16: 180 tokens/sec
FP8: 320 tokens/sec
= 1.8x speedup
```

**Step 2: Verify accuracy**

FP8 typically has <0.5% accuracy degradation (unverified as of 2026-12-01):
```python
# Run evaluation suite
# Compare FP8 vs FP16 on your tasks
# Verify acceptable accuracy
```

**Dynamic FP8 quantization** (no pre-quantized model needed):

```bash
# vLLM quantizes the weights at load time; fp8_per_block is the block-scaled variant
vllm serve MODEL --quantization fp8_per_tensor
# No model preparation required
```

## Model preparation

**Pre-quantized models (easiest)**:

1. Search HuggingFace: `[model name] AWQ` or `[model name] GPTQ`
2. Download or use directly: `TheBloke/[Model]-AWQ`
3. Launch with appropriate `--quantization` flag

**Quantize your own model**:

**AWQ** (AutoAWQ is deprecated; the vLLM 0.34 docs point to llm-compressor's AWQ examples):
```bash
# Install AutoAWQ (deprecated)
pip install autoawq

# Run quantization script
python quantize_awq.py --model MODEL --output OUTPUT
```

**GPTQ** (the vLLM 0.34 docs use GPTQModel):
```bash
# Install GPTQModel
pip install -U gptqmodel --no-build-isolation -v

# Run quantization script
python quantize_gptq.py --model MODEL --output OUTPUT
```

**Calibration data**:
- Use 128-512 diverse examples from target domain
- Representative of production inputs
- Higher quality calibration = better accuracy

## Accuracy vs compression trade-offs

**Empirical results** (Llama 2 70B on MMLU benchmark) (unverified as of 2026-12-01):

| Quantization | Accuracy | Memory | Speed | Production-Ready |
|--------------|----------|--------|-------|------------------|
| FP16 (baseline) | 100% | 140GB | 1.0x | ✅ (if memory available) |
| FP8 | 99.5% | 70GB | 1.8x | ✅ (compute capability 8.9+) |
| AWQ 4-bit | 99.0% | 35GB | 1.5x | ✅ (best for 70B) |
| GPTQ 4-bit | 98.5% | 35GB | 1.5x | ✅ (good compatibility) |

**When to use each**:

**No quantization (FP16)**:
- Have sufficient GPU memory
- Need absolute best accuracy
- Model <13B parameters

**FP8**:
- Using GPUs with compute capability 8.9+ (Ada, Hopper, Blackwell)
- Need best speed with minimal accuracy loss
- Production deployment

**AWQ 4-bit**:
- Need to fit 70B model in 40GB GPU
- Production deployment
- <1% accuracy loss acceptable

**GPTQ 4-bit**:
- Wide model support needed
- Not on Ada/Hopper/Blackwell GPUs (use FP8 there)
- 1-2% accuracy loss acceptable

**Testing strategy**:

1. **Baseline**: Measure FP16 accuracy on your evaluation set
2. **Quantize**: Create quantized version
3. **Evaluate**: Compare quantized vs baseline on same tasks
4. **Decide**: Accept if degradation < threshold (typically 1-2%)

**Example evaluation** (pseudo-code: `evaluate()`, `eval_suite` and the two models are placeholders):
```python
from evaluate import load_evaluation_suite

# Run on FP16 baseline
baseline_score = evaluate(model_fp16, eval_suite)

# Run on quantized
quant_score = evaluate(model_awq, eval_suite)

# Compare
degradation = (baseline_score - quant_score) / baseline_score * 100
print(f"Accuracy degradation: {degradation:.2f}%")

# Decision
if degradation < 1.0:
    print("✅ Quantization acceptable for production")
else:
    print("⚠️ Review accuracy loss")
```
