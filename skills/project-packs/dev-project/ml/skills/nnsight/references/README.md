# nnsight Reference Documentation

This directory contains comprehensive reference materials for nnsight.

## Contents

- [api.md](api.md) - Complete API reference for TransformersModel, tracing, and saving and editing values
- [tutorials.md](tutorials.md) - Step-by-step tutorials for local and remote interpretability

## Quick Links

- **Official Documentation**: https://nnsight.net/
- **GitHub Repository**: https://github.com/ndif-team/nnsight
- **NDIF (Remote Execution)**: https://ndif.us/
- **Community Forum**: https://discuss.ndif.us/ (unverified as of 2026-12-01)
- **Paper**: https://arxiv.org/abs/2407.14561 (ICLR 2025)

## Installation

```bash
# Basic installation
pip install "nnsight>=0.8"

# For vLLM support
pip install "nnsight[vllm]"
```

## Basic Usage

```python
from nnsight import TransformersModel

# Load model (LanguageModel is a deprecated alias since 0.8)
model = TransformersModel("openai-community/gpt2", task="text-generation", device_map="auto")

# Trace and access internals
with model.trace("The Eiffel Tower is in") as tracer:
    # Access layer output (GPT-2 blocks return a plain tensor)
    hidden = model.transformer.h[5].output.save()

    # Modify activations
    model.transformer.h[8].output[:] *= 0.5

    # Get final output (model.output is the HF output object)
    logits = model.output.logits.save()

# Access saved values outside context
print(hidden.shape)
```

## Key Concepts

### Tracing
The `trace()` context runs your code alongside the model's forward pass; read and write modules in the order they execute.

### Saved Values
Inside trace, module accesses return real tensors (no proxies). Call `.save()` (or `nnsight.save(...)`) on the values you need after the block; a saved value is the tensor itself.

### Remote Execution (NDIF)
Run the same code on massive models (70B+) without local GPUs. Remote runs send your prompts, intervention code and saved activations to NDIF's servers and need an NDIF API key that the human provides:

```python
# Same code, just add remote=True
with model.trace("Hello", remote=True):
    hidden = model.model.layers[40].output.save()
```

## NDIF Setup

1. Sign up at https://login.ndif.us/
2. Get API key
3. The human provides the key; never hardcode or print it. Set the environment variable before starting Python (`export NDIF_API_KEY=...`, read when nnsight is imported) or run `nnsight login` once per machine.

## Available Remote Models

- Llama-3.1-8B, 70B, 405B
- DeepSeek-R1 models
- Current list: https://nnsight.net/status/ (or `nnsight.status()`)
