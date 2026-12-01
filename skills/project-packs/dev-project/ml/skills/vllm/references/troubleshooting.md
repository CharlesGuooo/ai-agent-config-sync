# Troubleshooting Guide

> The `vllm serve` lines below show only the flags under discussion. Run a server with
> `--host 127.0.0.1` unless the human asks for remote access: without `--host`, vLLM listens on
> every interface.

## Contents
- Out of memory (OOM) errors
- Performance issues
- Model loading errors
- Network and connection issues
- Quantization problems
- Distributed serving issues
- Debugging tools and commands

## Out of memory (OOM) errors

### Symptom: `torch.cuda.OutOfMemoryError` during model loading

**Cause**: Model + KV cache exceeds available VRAM

**Solutions (try in order)**:

1. **Reduce GPU memory utilization**:
```bash
vllm serve MODEL --gpu-memory-utilization 0.7  # Try 0.7, 0.75, 0.8
```

2. **Reduce max sequence length**:
```bash
vllm serve MODEL --max-model-len 4096  # Instead of 8192
```

3. **Enable quantization** (`--quantization awq` needs an AWQ checkpoint; online FP8 works on a BF16/FP16 one):
```bash
vllm serve MODEL-AWQ --quantization awq  # 4x memory reduction (unverified as of 2026-12-01)
vllm serve MODEL --quantization fp8_per_tensor
```

4. **Use tensor parallelism** (multiple GPUs):
```bash
vllm serve MODEL --tensor-parallel-size 2  # Split across 2 GPUs
```

5. **Reduce max concurrent sequences**:
```bash
vllm serve MODEL --max-num-seqs 128  # Default: 256, or 1024 on H100/H200/B200-class GPUs
```

### Symptom: OOM during inference (not model loading)

**Cause**: KV cache fills up during generation

**Solutions**:

```bash
# Reduce KV cache allocation
vllm serve MODEL --gpu-memory-utilization 0.85

# Reduce batch size
vllm serve MODEL --max-num-seqs 64

# Reduce max tokens per request
# Set in client request: max_tokens=512
```

### Symptom: OOM with quantized model

**Cause**: Quantization overhead or incorrect configuration

**Solution**:
```bash
# Ensure quantization flag matches model
vllm serve TheBloke/Llama-2-70B-AWQ --quantization awq  # Must specify (unverified as of 2026-12-01)

# Try different dtype
vllm serve MODEL --quantization awq --dtype float16
```

## Performance issues

### Symptom: Low throughput (<50 req/sec expected >100)

**Diagnostic steps**:

1. **Check GPU utilization**:
```bash
watch -n 1 nvidia-smi
# GPU utilization should be >80%
```

If <80%, increase concurrent requests:
```bash
vllm serve MODEL --max-num-seqs 512  # Default: 256, or 1024 on H100/H200/B200-class GPUs
```

2. **Check if memory-bound**:
```bash
# If memory at 100% but GPU <80%, reduce sequence length
vllm serve MODEL --max-model-len 4096
```

3. **Check optimizations**: prefix caching and chunked prefill are on by default in vLLM 0.34;
make sure neither was turned off (`--no-enable-prefix-caching`, `--no-enable-chunked-prefill`):
```bash
vllm serve MODEL --max-num-seqs 512
```

4. **Check tensor parallelism settings**:
```bash
# The model's attention-head count must be divisible by the TP size (vLLM rejects other sizes)
vllm serve MODEL --tensor-parallel-size 4  # e.g. not 3 or 5 for a 32- or 64-head model
```

### Symptom: High TTFT (time to first token >1 second)

**Causes and solutions**:

**Long prompts**: chunked prefill is on by default in vLLM 0.34; check it was not turned off
with `--no-enable-chunked-prefill`.

**No prefix caching**: prefix caching (repeated prompts) is on by default in vLLM 0.34; check it
was not turned off with `--no-enable-prefix-caching`.

**Too many concurrent requests**:
```bash
vllm serve MODEL --max-num-seqs 64  # Reduce to prioritize latency
```

**Model too large for single GPU**:
```bash
vllm serve MODEL --tensor-parallel-size 2  # Parallelize prefill
```

### Symptom: Slow token generation (low tokens/sec)

**Diagnostic**:
```bash
# Check if model is correct size
vllm serve MODEL  # Should see model size in logs

# Check speculative decoding (the draft must share the target's tokenizer)
vllm serve MODEL --speculative-config '{"method": "draft_model", "model": "DRAFT_MODEL", "num_speculative_tokens": 5}'
```

**On GPUs with compute capability 8.9+** (Ada, Hopper, Blackwell), quantize to FP8 at load time:
```bash
vllm serve MODEL --quantization fp8_per_tensor
```

## Model loading errors

### Symptom: `OSError: MODEL not found`

**Causes**:

1. **Model name typo**:
```bash
# Check exact model name on HuggingFace
vllm serve meta-llama/Llama-3.1-8B-Instruct  # Correct capitalization
```

2. **Private/gated model**:
```bash
# Login to HuggingFace first (huggingface_hub 2.x ships only the `hf` CLI)
hf auth login
# Then run vLLM
vllm serve meta-llama/Llama-3.1-70B-Instruct
```

3. **Custom model needs trust flag**:
```bash
vllm serve MODEL --trust-remote-code
```

### Symptom: `ValueError: Tokenizer not found`

**Solution**:
```bash
# Download model manually first
python -c "from transformers import AutoTokenizer; AutoTokenizer.from_pretrained('MODEL')"

# Then launch vLLM
vllm serve MODEL
```

### Symptom: `ImportError: No module named 'flash_attn'`

**Solution**:
```bash
# Install flash attention (the vLLM source tree also ships its own `vllm.vllm_flash_attn` package)
pip install flash-attn --no-build-isolation

# Or select another attention backend (vLLM has no --disable-flash-attn flag)
vllm serve MODEL --attention-backend TRITON_ATTN
```

## Network and connection issues

### Symptom: `Connection refused` when querying server

**Diagnostic**:

1. **Check server is running**:
```bash
curl http://localhost:8000/health
```

2. **Check port binding**: without `--host`, vLLM listens on every interface; these docs bind
`--host 127.0.0.1`. Open a server to other machines only when the human asks, and then require an
API key (it guards `/v1/*`, not `/health` or `/metrics`):
```bash
# Remote access, only when asked: VLLM_API_KEY must already be set (or pass --api-key)
vllm serve MODEL --host 0.0.0.0 --port 8000

# Check if port is in use
lsof -i :8000
```

3. **Check firewall** (this opens the port to the network; only when the human asks):
```bash
# Allow port through firewall
sudo ufw allow 8000
```

### Symptom: Slow response times over network

**Solutions**:

1. **Increase timeout**:
```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="EMPTY",
    timeout=300.0  # 5 minute timeout
)
```

2. **Check network latency**:
```bash
ping SERVER_IP  # Should be <10ms for local network
```

3. **Use connection pooling**:
```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

session = requests.Session()
retries = Retry(total=3, backoff_factor=1)
session.mount('http://', HTTPAdapter(max_retries=retries))
```

## Quantization problems

### Symptom: `RuntimeError: Quantization format not supported`

**Solution**:
```bash
# Ensure correct quantization method
vllm serve MODEL --quantization awq  # For AWQ models
vllm serve MODEL --quantization gptq  # For GPTQ models

# Check model card for quantization type
```

### Symptom: Poor quality outputs after quantization

**Diagnostic**:

1. **Verify model is correctly quantized**:
```bash
# Check model config.json for quantization_config
cat ~/.cache/huggingface/hub/models--MODEL/config.json
```

2. **Try different quantization method**:
```bash
# If AWQ quality issues, try FP8 (compute capability 8.9+; online FP8 for a BF16/FP16 checkpoint)
vllm serve MODEL --quantization fp8_per_tensor

# Or use less aggressive quantization
vllm serve MODEL  # No quantization
```

3. **Increase temperature for better diversity**:
```python
sampling_params = SamplingParams(temperature=0.8, top_p=0.95)
```

## Distributed serving issues

### Symptom: `RuntimeError: Distributed init failed`

**Diagnostic**:

1. **Check the launch flags** (vLLM does not read `MASTER_ADDR`, `RANK` or `WORLD_SIZE`): every
node needs the same `--nnodes`, `--master-addr` and `--master-port`, a unique `--node-rank`
(0, 1, 2, ...), and `--headless` on every node except the head.

2. **Check network connectivity**:
```bash
# From a worker node to the head node
ping HEAD_IP
nc -zv HEAD_IP 29501  # --master-port defaults to 29501
```

3. **Check NCCL settings**:
```bash
export NCCL_DEBUG=INFO
export NCCL_SOCKET_IFNAME=eth0  # Or your network interface
vllm serve MODEL --tensor-parallel-size 8
```

### Symptom: `NCCL error: unhandled cuda error`

**Solutions**:

```bash
# Set NCCL to use correct network interface
export NCCL_SOCKET_IFNAME=eth0  # Replace with your interface

# Increase timeout (unverified as of 2026-12-01)
export NCCL_TIMEOUT=1800  # 30 minutes

# Disable P2P for debugging
export NCCL_P2P_DISABLE=1
```

## Debugging tools and commands

### Enable debug logging

```bash
export VLLM_LOGGING_LEVEL=DEBUG
vllm serve MODEL
```

### Monitor GPU usage

```bash
# Real-time GPU monitoring
watch -n 1 nvidia-smi

# Memory breakdown
nvidia-smi --query-gpu=memory.used,memory.free --format=csv -l 1
```

### Profile performance

```bash
# Built-in benchmarking
vllm bench throughput \
  --model MODEL \
  --input-len 128 \
  --output-len 256 \
  --num-prompts 100

vllm bench latency \
  --model MODEL \
  --input-len 128 \
  --output-len 256 \
  --batch-size 8
```

### Check metrics

```bash
# Prometheus metrics (served on the API port)
curl http://localhost:8000/metrics

# Filter for specific metrics
curl -s http://localhost:8000/metrics | grep '^vllm:time_to_first_token'

# Key metrics to monitor:
# - vllm:time_to_first_token_seconds
# - vllm:inter_token_latency_seconds
# - vllm:num_requests_running
# - vllm:kv_cache_usage_perc
# - vllm:request_success_total
```

### Test server health

```bash
# Health check
curl http://localhost:8000/health

# Model info
curl http://localhost:8000/v1/models

# Test completion
curl http://localhost:8000/v1/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "MODEL",
    "prompt": "Hello",
    "max_tokens": 10
  }'
```

### Common environment variables

```bash
# CUDA settings
export CUDA_VISIBLE_DEVICES=0,1,2,3  # Limit to specific GPUs

# vLLM settings
export VLLM_LOGGING_LEVEL=DEBUG
export VLLM_TRACE_FUNCTION=1  # Profile functions

# NCCL settings (distributed)
export NCCL_DEBUG=INFO
export NCCL_SOCKET_IFNAME=eth0
export NCCL_IB_DISABLE=0  # Enable InfiniBand
```

### Collect diagnostic info for bug reports

```bash
# System info
nvidia-smi
python --version
pip show vllm

# vLLM version and config
vllm --version
python -c "import vllm; print(vllm.__version__)"

# Run with debug logging
export VLLM_LOGGING_LEVEL=DEBUG
vllm serve MODEL 2>&1 | tee vllm_debug.log

# Include in bug report:
# - vllm_debug.log
# - nvidia-smi output
# - Full command used
# - Expected vs actual behavior
```
