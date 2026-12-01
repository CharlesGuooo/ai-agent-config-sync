---
name: vllm
description: >-
  Runs LLMs with vLLM: offline batch generation for experiments and evaluation, and an
  OpenAI-compatible server, with tensor parallelism, quantization and prefix caching. Use for bulk
  generation, sampling for evaluation or RL data, or serving a model locally: "vLLM 批量推理",
  "本地起推理服务". Includes the recipe for reproducible offline generation.
license: MIT
compatibility: "local-tools — vllm 0.34 (Python 3.11-3.14) on NVIDIA or AMD GPUs; Hugging Face model downloads; a server binds a local port, so keep it off public interfaces unless asked"
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  skill-author: Orchestra Research
  last-reviewed: "2026-12-01"
  scanner-note: >-
    2026-12-01. skill-scanner: 0 findings. skillspector (--no-llm): DO_NOT_INSTALL, 54, all issues
    reviewed and none real: --ipc=host as vLLM's Docker documentation requires (not privileged
    mode), an image tag on a continuation line of a locally built image, sudo ufw shown only for
    when the human asks to open a port, and curl to localhost to query the server.
  source: >-
    Adapted from Orchestra-Research/AI-Research-SKILLs `12-inference-serving/vllm` (MIT) at 72c8b2c.
---

# vLLM - High-Performance LLM Serving

## Quick start

vLLM achieves 24x higher throughput than standard transformers through PagedAttention (block-based KV cache) and continuous batching (mixing prefill/decode requests). (unverified as of 2026-12-01)

**Installation**:
```bash
pip install vllm
```

**Basic offline inference**:
```python
from vllm import LLM, SamplingParams

llm = LLM(model="meta-llama/Llama-3.1-8B-Instruct")
sampling = SamplingParams(temperature=0.7, max_tokens=256)

outputs = llm.generate(["Explain quantum computing"], sampling)
print(outputs[0].outputs[0].text)
```

**OpenAI-compatible server** (without `--host`, vLLM listens on every interface, so bind loopback):
```bash
vllm serve meta-llama/Llama-3.1-8B-Instruct --host 127.0.0.1

# Query with OpenAI SDK
python -c "
from openai import OpenAI
client = OpenAI(base_url='http://localhost:8000/v1', api_key='EMPTY')
print(client.chat.completions.create(
    model='meta-llama/Llama-3.1-8B-Instruct',
    messages=[{'role': 'user', 'content': 'Hello!'}]
).choices[0].message.content)
"
```

Make a server reachable from other machines only when the human asks. Then bind `--host 0.0.0.0`
and require a key: `export VLLM_API_KEY=...` before `vllm serve` (or pass `--api-key`); clients send
`Authorization: Bearer <key>`. The key guards `/v1/*` but not `/health` or `/metrics`.

## Reproducible offline generation

vLLM does not guarantee reproducible results by default (vLLM 0.34 docs: `usage/reproducibility.md`,
`features/batch_invariance.md`):

- `LLM(seed=...)` defaults to `0` and cannot be unset; also pass a per-request `SamplingParams(seed=...)`.
  Seeds alone do not make outputs reproducible.
- Offline, choose one: set `VLLM_BATCH_INVARIANT=1` before importing vllm, so outputs no longer depend
  on batch size or request order; or set `VLLM_ENABLE_V1_MULTIPROCESSING=0`, which makes scheduling
  deterministic but also changes the random state of the calling script. A server can only use batch
  invariance.
- Batch invariance is beta and slower. It needs an NVIDIA GPU with compute capability 8.0 or higher,
  an AMD Instinct GPU (gfx90a, gfx942, gfx950) or an Intel XPU with Triton; under tensor parallelism,
  all-reduce sizes must be a multiple of 16 bytes.
- Results repeat only on the same hardware with the same vLLM version: record the GPU model, the vLLM
  version and the model revision with every run.

```python
import os
os.environ["VLLM_BATCH_INVARIANT"] = "1"  # must be set before importing vllm

from vllm import LLM, SamplingParams

llm = LLM(model="meta-llama/Llama-3.1-8B-Instruct", revision="<commit-sha>", seed=0)
sampling = SamplingParams(temperature=0.7, top_p=0.95, max_tokens=512, seed=42)
outputs = llm.generate(prompts, sampling)
```

## Common workflows

### Workflow 1: Production API deployment

Copy this checklist and track progress:

```
Deployment Progress:
- [ ] Step 1: Configure server settings
- [ ] Step 2: Test with limited traffic
- [ ] Step 3: Enable monitoring
- [ ] Step 4: Deploy to production
- [ ] Step 5: Verify performance metrics
```

**Step 1: Configure server settings**

Choose configuration based on your model size:

```bash
# For 7B-13B models on single GPU
vllm serve meta-llama/Llama-3.1-8B-Instruct \
  --host 127.0.0.1 \
  --gpu-memory-utilization 0.9 \
  --max-model-len 8192 \
  --port 8000

# For 30B-70B models with tensor parallelism. --quantization awq needs an AWQ checkpoint;
# on an unquantized one (e.g. meta-llama/Llama-2-70b-hf) vLLM cannot find the AWQ config.
vllm serve hugging-quants/Meta-Llama-3.1-70B-Instruct-AWQ-INT4 \
  --host 127.0.0.1 \
  --tensor-parallel-size 4 \
  --gpu-memory-utilization 0.9 \
  --quantization awq \
  --port 8000

# For production: prefix caching is on by default, and Prometheus metrics are served
# at /metrics on the API port (vLLM has no --enable-metrics or --metrics-port flag)
vllm serve meta-llama/Llama-3.1-8B-Instruct \
  --host 127.0.0.1 \
  --gpu-memory-utilization 0.9 \
  --port 8000
```

**Step 2: Test with limited traffic**

Run load test before production:

```bash
# Install load testing tool
pip install locust

# Create test_load.py with sample requests
# Run: locust -f test_load.py --host http://localhost:8000
```

Verify TTFT (time to first token) < 500ms and throughput > 100 req/sec.

**Step 3: Enable monitoring**

vLLM exposes Prometheus metrics at `/metrics` on the API port:

```bash
curl -s http://localhost:8000/metrics | grep '^vllm:'
```

Key metrics to monitor:
- `vllm:time_to_first_token_seconds` - Latency
- `vllm:num_requests_running` - Active requests
- `vllm:kv_cache_usage_perc` - KV cache utilization

**Step 4: Deploy to production**

Use Docker for consistent deployment:

```bash
# Run vLLM in Docker. Inside the container vLLM listens on all interfaces, so publish the
# port on the host's loopback only; -e HF_TOKEN passes the host's token for gated models.
docker run --gpus all --ipc=host -p 127.0.0.1:8000:8000 \
  -e HF_TOKEN \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  vllm/vllm-openai:v0.34.0 \
  --model meta-llama/Llama-3.1-8B-Instruct \
  --gpu-memory-utilization 0.9
```

**Step 5: Verify performance metrics**

Check that deployment meets targets:
- TTFT < 500ms (for short prompts)
- Throughput > target req/sec
- GPU utilization > 80%
- No OOM errors in logs

### Workflow 2: Offline batch inference

For processing large datasets without server overhead.

Copy this checklist:

```
Batch Processing:
- [ ] Step 1: Prepare input data
- [ ] Step 2: Configure LLM engine
- [ ] Step 3: Run batch inference
- [ ] Step 4: Process results
```

**Step 1: Prepare input data**

```python
# Load prompts from file
prompts = []
with open("prompts.txt") as f:
    prompts = [line.strip() for line in f]

print(f"Loaded {len(prompts)} prompts")
```

**Step 2: Configure LLM engine**

```python
from vllm import LLM, SamplingParams

llm = LLM(
    model="meta-llama/Llama-3.1-8B-Instruct",
    tensor_parallel_size=2,  # Use 2 GPUs
    gpu_memory_utilization=0.9,
    max_model_len=4096
)

sampling = SamplingParams(
    temperature=0.7,
    top_p=0.95,
    max_tokens=512,
    stop=["</s>", "\n\n"]
)
```

**Step 3: Run batch inference**

vLLM automatically batches requests for efficiency:

```python
# Process all prompts in one call
outputs = llm.generate(prompts, sampling)

# vLLM handles batching internally
# No need to manually chunk prompts
```

**Step 4: Process results**

```python
# Extract generated text
results = []
for output in outputs:
    prompt = output.prompt
    generated = output.outputs[0].text
    results.append({
        "prompt": prompt,
        "generated": generated,
        "tokens": len(output.outputs[0].token_ids)
    })

# Save to file
import json
with open("results.jsonl", "w") as f:
    for result in results:
        f.write(json.dumps(result) + "\n")

print(f"Processed {len(results)} prompts")
```

### Workflow 3: Quantized model serving

Fit large models in limited GPU memory.

```
Quantization Setup:
- [ ] Step 1: Choose quantization method
- [ ] Step 2: Find or create quantized model
- [ ] Step 3: Launch with quantization flag
- [ ] Step 4: Verify accuracy
```

**Step 1: Choose quantization method**

- **AWQ**: Best for 70B models, minimal accuracy loss
- **GPTQ**: Wide model support, good compression
- **FP8**: W8A8 on GPUs with compute capability 8.9+ (Ada, Hopper, Blackwell); weight-only (W8A16) on Turing/Ampere

**Step 2: Find or create quantized model**

Use pre-quantized models from HuggingFace:

```bash
# Search for AWQ models
# Example: TheBloke/Llama-2-70B-AWQ
```

**Step 3: Launch with quantization flag**

```bash
# Using pre-quantized model
vllm serve TheBloke/Llama-2-70B-AWQ \
  --host 127.0.0.1 \
  --quantization awq \
  --tensor-parallel-size 1 \
  --gpu-memory-utilization 0.95

# Results: 70B model in ~40GB VRAM (unverified as of 2026-12-01)
```

**Step 4: Verify accuracy**

Test outputs match expected quality:

```python
# Compare quantized vs non-quantized responses
# Verify task-specific performance unchanged
```

## When to use vs alternatives

**Use vLLM when:**
- Deploying production LLM APIs (100+ req/sec)
- Serving OpenAI-compatible endpoints
- Limited GPU memory but need large models
- Multi-user applications (chatbots, assistants)
- Need low latency with high throughput

**Use alternatives instead:**
- **llama.cpp**: CPU/edge inference, single-user
- **HuggingFace transformers**: Research, prototyping, one-off generation
- **TensorRT-LLM**: NVIDIA-only, need absolute maximum performance
- **Text-Generation-Inference**: Already in HuggingFace ecosystem

## Common issues

**Issue: Out of memory during model loading**

Reduce memory usage:
```bash
vllm serve MODEL \
  --gpu-memory-utilization 0.7 \
  --max-model-len 4096
```

Or use quantization. `--quantization awq` needs an AWQ checkpoint; quantize a BF16/FP16 checkpoint
to FP8 at load time instead (plain `--quantization fp8` is deprecated for this in vLLM 0.34):
```bash
vllm serve MODEL-AWQ --quantization awq
vllm serve MODEL --quantization fp8_per_tensor
```

**Issue: Slow first token (TTFT > 1 second)**

Prefix caching (repeated prompts) and chunked prefill (long prompts) are on by default in vLLM 0.34.
Check that neither was turned off with `--no-enable-prefix-caching` or `--no-enable-chunked-prefill`.

**Issue: Model not found error**

Use `--trust-remote-code` for custom models:
```bash
vllm serve MODEL --trust-remote-code
```

**Issue: Low throughput (<50 req/sec)**

Increase concurrent sequences (default 256; 1024 on H100/H200/B200-class GPUs):
```bash
vllm serve MODEL --max-num-seqs 512
```

Check GPU utilization with `nvidia-smi` - should be >80%.

**Issue: Inference slower than expected**

Use a tensor-parallel size that divides the model's attention-head count (vLLM rejects others):
```bash
vllm serve MODEL --tensor-parallel-size 4  # e.g. not 3 for a 32- or 64-head model
```

Enable speculative decoding for faster generation. The draft must use the target's tokenizer;
vLLM rejects a draft whose vocabulary size differs:
```bash
vllm serve MODEL --speculative-config '{"method": "draft_model", "model": "DRAFT_MODEL", "num_speculative_tokens": 5}'
```

## Advanced topics

**Server deployment patterns**: See [references/server-deployment.md](references/server-deployment.md) for Docker, Kubernetes, and load balancing configurations.

**Performance optimization**: See [references/optimization.md](references/optimization.md) for PagedAttention tuning, continuous batching details, and benchmark results.

**Quantization guide**: See [references/quantization.md](references/quantization.md) for AWQ/GPTQ/FP8 setup, model preparation, and accuracy comparisons.

**Troubleshooting**: See [references/troubleshooting.md](references/troubleshooting.md) for detailed error messages, debugging steps, and performance diagnostics.

## Hardware requirements

- **Small models (7B-13B)**: 1x A10 (24GB) or A100 (40GB)
- **Medium models (30B-40B)**: 2x A100 (40GB) with tensor parallelism
- **Large models (70B+)**: 4x A100 (40GB) or 2x A100 (80GB), use AWQ/GPTQ

Supported platforms: NVIDIA (primary), AMD ROCm, Intel GPUs, TPUs

## Resources

- Official docs: https://docs.vllm.ai
- GitHub: https://github.com/vllm-project/vllm
- Paper: "Efficient Memory Management for Large Language Model Serving with PagedAttention" (SOSP 2023)
- Community: https://discuss.vllm.ai

Sources: adapted from Orchestra-Research/AI-Research-SKILLs `12-inference-serving/vllm` (MIT); commands checked against vllm 0.34.0 source on 2026-12-01.
