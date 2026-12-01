---
name: nnsight
description: >-
  Interprets and intervenes on any PyTorch model with nnsight: tracing contexts, saving and
  editing activations, activation patching across prompts, multi-token generation, and optional
  remote execution of very large models on NDIF. Use when interventions must reach models that
  TransformerLens does not support or that are too large to run locally: "nnsight 干预",
  "NDIF 远程跑大模型". Remote execution sends prompts and activations off the machine.
license: MIT
compatibility: "local-tools — nnsight 0.8 (Python 3.10+) with PyTorch locally; remote=True needs an NDIF API key and sends prompts and activations to NDIF servers"
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  skill-author: Orchestra Research
  last-reviewed: "2026-12-01"
  source: >-
    Adapted from Orchestra-Research/AI-Research-SKILLs `04-mechanistic-interpretability/nnsight` (MIT) at 5b0d8bf.
---

# nnsight: Transparent Access to Neural Network Internals

nnsight (/ɛn.saɪt/) enables researchers to interpret and manipulate the internals of any PyTorch model, with the unique capability of running the same code locally on small models or remotely on massive models (70B+) via NDIF.

**GitHub**: [ndif-team/nnsight](https://github.com/ndif-team/nnsight) (730+ stars)
**Paper**: [NNsight and NDIF: Democratizing Access to Foundation Model Internals](https://arxiv.org/abs/2407.14561) (ICLR 2025)

## Key Value Proposition

**Write once, run anywhere**: The same interpretability code works on GPT-2 locally or Llama-3.1-405B remotely. Just toggle `remote=True`.

```python
# Local execution (small model)
with model.trace("Hello world"):
    hidden = model.transformer.h[5].output.save()

# Remote execution (massive model) - same code! Sends the prompt, your intervention
# code and the saved activations to NDIF servers; needs an NDIF key the human provides.
with model.trace("Hello world", remote=True):
    hidden = model.model.layers[40].output.save()
```

## When to Use nnsight

**Use nnsight when you need to:**
- Run interpretability experiments on models too large for local GPUs (70B, 405B)
- Work with any PyTorch architecture (transformers, Mamba, custom models)
- Perform multi-token generation interventions
- Share activations between different prompts
- Access full model internals without reimplementation

**Consider alternatives when:**
- You want consistent API across models → Use **TransformerLens**
- You need declarative, shareable interventions → Use **pyvene**
- You're training SAEs → Use **SAELens**
- You only work with small models locally → **TransformerLens** may be simpler

## Installation

```bash
# Basic installation
pip install "nnsight>=0.8"

# For vLLM support
pip install "nnsight[vllm]"
```

For remote NDIF execution, sign up at [login.ndif.us](https://login.ndif.us) for an API key. Remote runs send your prompts, intervention code and saved activations to NDIF's servers; the human provides the key (see NDIF Setup).

## Core Concepts

### TransformersModel Wrapper

```python
from nnsight import TransformersModel

# Load model (uses HuggingFace under the hood; LanguageModel is a deprecated alias since 0.8)
model = TransformersModel("openai-community/gpt2", task="text-generation", device_map="auto")

# For larger models
model = TransformersModel("meta-llama/Llama-3.1-8B", task="text-generation", device_map="auto")
```

### Tracing Context

The `trace` context runs your code alongside the model's forward pass on real tensors. Within one trace, read and write modules in the order the model executes them:

```python
from nnsight import TransformersModel

# attn_implementation="eager" is needed to read attention weights
model = TransformersModel("gpt2", task="text-generation", device_map="auto",
                          attn_implementation="eager")

with model.trace("The Eiffel Tower is in") as tracer:
    # Access attention patterns (attention modules return a tuple; [1] is the weights)
    attn = model.transformer.h[5].attn.output[1].save()  # [batch, heads, q_pos, k_pos]

    # Access any module's output (GPT-2 blocks return a plain tensor)
    hidden_states = model.transformer.h[5].output.save()

    # Modify activations
    model.transformer.h[8].output[:] = 0  # Zero out layer 8

    # Get final output (model.output is the HF output object)
    logits = model.output.logits.save()

# After context exits, access saved values
print(hidden_states.shape)  # [batch, seq, hidden]
```

### Values Inside a Trace

Inside `trace`, module accesses return the real tensors, not proxies. Only values marked with `.save()` or `nnsight.save(...)` exist after the block; a saved value is the value itself (there is no `.value`):

```python
with model.trace("Hello"):
    # Real tensors: print, .shape and .mean() work inside the block
    h5_out = model.transformer.h[5].output     # [batch, seq, hidden]
    h5_mean = h5_out.mean(dim=-1)
    h5_saved = h5_mean.save()                   # Save for later access
```

## Workflow 1: Activation Analysis

### Step-by-Step

```python
import nnsight
from nnsight import TransformersModel
import torch

# attn_implementation="eager" is needed to read attention weights
model = TransformersModel("gpt2", task="text-generation", device_map="auto",
                          attn_implementation="eager")

prompt = "The capital of France is"

with model.trace(prompt) as tracer:
    # Save the containers; append unsaved values to them
    layer_outputs = nnsight.save([])
    attn_patterns = nnsight.save([])
    for i in range(12):  # GPT-2 has 12 layers
        # 1. Attention weights (after softmax); block i's attention runs before its output
        attn_patterns.append(model.transformer.h[i].attn.output[1])
        # 2. Layer output
        layer_outputs.append(model.transformer.h[i].output)

    # 3. Get final logits
    logits = model.output.logits.save()

# 4. Analyze outside context
for i, layer_out in enumerate(layer_outputs):
    print(f"Layer {i} output shape: {layer_out.shape}")
    print(f"Layer {i} norm: {layer_out.norm().item():.3f}")

# 5. Find top predictions
probs = torch.softmax(logits[0, -1], dim=-1)
top_tokens = probs.topk(5)
for token, prob in zip(top_tokens.indices, top_tokens.values):
    print(f"{model.tokenizer.decode(token)}: {prob.item():.3f}")
```

### Checklist
- [ ] Load model with TransformersModel wrapper
- [ ] Use trace context for operations, reading modules in forward order
- [ ] Call `.save()` on values you need after context
- [ ] Access saved values outside context
- [ ] Use `.shape`, `.norm()`, etc. for analysis

## Workflow 2: Activation Patching

### Step-by-Step

```python
from nnsight import TransformersModel
import torch

model = TransformersModel("gpt2", task="text-generation", device_map="auto")

clean_prompt = "The Eiffel Tower is in"
corrupted_prompt = "The Colosseum is in"

# 1. Get clean activations
with model.trace(clean_prompt) as tracer:
    clean_hidden = model.transformer.h[8].output.save()

# 2. Patch clean into corrupted run
with model.trace(corrupted_prompt) as tracer:
    # Replace layer 8 output with clean activations
    model.transformer.h[8].output[:] = clean_hidden

    patched_logits = model.output.logits.save()

# 3. Compare predictions
paris_token = model.tokenizer.encode(" Paris")[0]
rome_token = model.tokenizer.encode(" Rome")[0]

patched_probs = torch.softmax(patched_logits[0, -1], dim=-1)
print(f"Paris prob: {patched_probs[paris_token].item():.3f}")
print(f"Rome prob: {patched_probs[rome_token].item():.3f}")
```

### Systematic Patching Sweep

```python
import nnsight

# Clean activations of every layer, in one trace
with model.trace(clean_prompt):
    clean_cache = nnsight.save([block.output for block in model.transformer.h])

def patch_layer_position(layer, position, clean_cache, corrupted_prompt):
    """Patch single layer/position from clean to corrupted."""
    with model.trace(corrupted_prompt) as tracer:
        # Patch only specific position
        model.transformer.h[layer].output[:, position, :] = clean_cache[layer][:, position, :]

        logits = model.output.logits.save()

    return logits

def compute_metric(logits):
    return (logits[0, -1, paris_token] - logits[0, -1, rome_token]).item()

# Sweep over all layers and positions (both prompts have the same token count)
seq_len = clean_cache[0].shape[1]
results = torch.zeros(12, seq_len)
for layer in range(12):
    for pos in range(seq_len):
        logits = patch_layer_position(layer, pos, clean_cache, corrupted_prompt)
        results[layer, pos] = compute_metric(logits)
```

## Workflow 3: Remote Execution with NDIF

Run the same experiments on massive models without local GPUs. A remote run sends your prompts, your intervention code and every activation you save to NDIF's servers, and needs an NDIF API key that the human provides (see NDIF Setup). Use it only for data that may leave the machine.

### Step-by-Step

```python
from nnsight import TransformersModel

# 1. Load large model (built on the meta device; the weights stay on NDIF)
model = TransformersModel("meta-llama/Llama-3.1-70B", task="text-generation")

# 2. Same code, just add remote=True
with model.trace("The meaning of life is", remote=True) as tracer:
    # Access internals of 70B model!
    layer_40_out = model.model.layers[40].output.save()
    logits = model.output.logits.save()

# 3. Results returned from NDIF
print(f"Layer 40 shape: {layer_40_out.shape}")

# 4. Generation with interventions: generate() is its own context. Bound the step
# loop and hold the run to it (min_new_tokens), or the statements after the loop are dropped.
with model.generate("What is 2+2?", max_new_tokens=50, min_new_tokens=50,
                    do_sample=False, remote=True) as tracer:
    for step in tracer.iter[:50]:
        # Intervene at every generation step
        model.model.layers[20].output[:, -1, :] *= 1.5
    output = tracer.result.save()  # prompt + generated token ids
```

### NDIF Setup

1. Sign up at [login.ndif.us](https://login.ndif.us)
2. Get API key
3. The human provides the key; never hardcode or print it:

```bash
# Environment variable, read when nnsight is imported (set it before starting Python)
export NDIF_API_KEY="<key provided by the human>"

# Or store it once per machine (prompts for the key without echoing it)
nnsight login
```

```python
# Or from Python, with a key the human types in (saved to nnsight's user config)
from getpass import getpass
from nnsight import CONFIG
CONFIG.set_default_api_key(getpass("NDIF API key: "))
```

### Available Models on NDIF

- Llama-3.1-8B, 70B, 405B
- DeepSeek-R1 models
- Various open-weight models (check [nnsight.net/status](https://nnsight.net/status/) or `nnsight.status()` for the current list)

## Workflow 4: Cross-Prompt Activation Sharing

Share activations between different inputs in a single trace.

```python
from nnsight import TransformersModel

model = TransformersModel("gpt2", task="text-generation", device_map="auto")

with model.trace() as tracer:
    # A write in one invoke that uses a value from another needs a barrier;
    # without it the write reads cat_hidden before it exists (NameError)
    barrier = tracer.barrier(2)

    # First prompt
    with tracer.invoke("The cat sat on the"):
        cat_hidden = model.transformer.h[6].output.clone()
        barrier()

    # Second prompt - inject cat's activations
    with tracer.invoke("The dog ran through the"):
        barrier()
        # Replace with cat's activations at layer 6
        model.transformer.h[6].output[:] = cat_hidden
        dog_with_cat = model.output.logits.save()

# The dog prompt now has cat's internal representations
```

## Workflow 5: Gradient-Based Analysis

Access gradients during backward pass.

```python
from nnsight import TransformersModel
import torch

model = TransformersModel("gpt2", task="text-generation", device_map="auto")
target_token = model.tokenizer.encode(" jumps")[0]

with model.trace("The quick brown fox") as tracer:
    # Activation whose gradient we want
    hidden = model.transformer.h[5].output

    logits = model.output.logits

    # Compute loss on specific token
    loss = -logits[0, -1, target_token]

    # Backward pass, run interleaved with this block: read .grad inside it
    with loss.backward():
        grad = hidden.grad.clone().save()

# Access gradients
print(f"Gradient shape: {grad.shape}")
print(f"Gradient norm: {grad.norm().item():.3f}")
```

**Note**: Gradients are not available on vLLM-backed models. They do work on NDIF remote runs.

## Common Issues & Solutions

### Issue: Module path differs between models
```python
# GPT-2 structure (decoder blocks return a plain tensor)
model.transformer.h[5].output

# LLaMA structure
model.model.layers[5].output

# Solution: Check model structure
print(model)  # See actual module names
```

### Issue: Forgetting to save
```python
# WRONG: Value not accessible outside trace
with model.trace("Hello"):
    hidden = model.transformer.h[5].output  # Not saved!

print(hidden)  # NameError: name 'hidden' is not defined

# RIGHT: Call .save() (or nnsight.save(...)) inside the trace
with model.trace("Hello"):
    hidden = model.transformer.h[5].output.save()

print(hidden)  # Works!
```

### Issue: Long remote jobs
```python
# There is no timeout= option (unrecognized keyword arguments go to the model's forward).
# Submit without holding a connection, then poll; sessions have a server-side time limit,
# so split long sweeps across several sessions.
import time

with model.trace("prompt", remote=True, blocking=False) as tracer:
    logits = model.lm_head.output.save()

backend = tracer.backend
while (result := backend()) is None:   # None until the job completes
    time.sleep(1)
logits = result["logits"]              # saves come back keyed by variable name
```

### Issue: Memory with many saved activations
```python
import nnsight

# Memory heavy: saves every block's output
with model.trace("prompt"):
    all_layers = nnsight.save([block.output for block in model.transformer.h])

# Better: save specific layers (bind saved values to a name, or they don't come back)
with model.trace("prompt"):
    key_layers = nnsight.save([model.transformer.h[i].output for i in (0, 5, 11)])
```

### Issue: vLLM gradient limitation
```python
# vLLM doesn't support gradients
# Use standard execution for gradient analysis
model = TransformersModel("gpt2", task="text-generation", device_map="auto")  # Not vLLM
```

## Key API Reference

| Method/Property | Purpose |
|-----------------|---------|
| `model.trace(prompt, remote=False)` | Start tracing context (one forward pass) |
| `value.save()` / `nnsight.save(value)` | Save value for access after trace |
| `module.output[:] = ...` | In-place edit of an activation (patching) |
| `tracer.invoke(prompt)` | Add prompt within trace |
| `tracer.barrier(n)` | Order a cross-invoke write after the read it depends on |
| `model.generate(prompt, max_new_tokens=N)` | Generation context; token ids on `tracer.result`, steps via `tracer.iter[...]` |
| `model.output` | The forward's return value (`model.output.logits` for logits) |
| `model._module` | Underlying HuggingFace model |

## Comparison with Other Tools

| Feature | nnsight | TransformerLens | pyvene |
|---------|---------|-----------------|--------|
| Any architecture | Yes | Transformers only | Yes |
| Remote execution | Yes (NDIF) | No | No |
| Consistent API | No | Yes | Yes |
| Deferred execution | Yes | No | No |
| HuggingFace native | Yes | Reimplemented | Yes |
| Shareable configs | No | No | Yes |

## Reference Documentation

For detailed API documentation, tutorials, and advanced usage, see the `references/` folder:

| File | Contents |
|------|----------|
| [references/README.md](references/README.md) | Overview and quick start guide |
| [references/api.md](references/api.md) | Complete API reference for TransformersModel, tracing, saving and editing values |
| [references/tutorials.md](references/tutorials.md) | Step-by-step tutorials for local and remote interpretability |

## External Resources

### Tutorials
- [Getting Started](https://nnsight.net/getting-started/)
- [Features Overview](https://nnsight.net/features/)
- [Remote Execution](https://nnsight.net/features/15_remote_execution/)
- [Tutorials](https://nnsight.net/tutorials/)

### Official Documentation
- [Official Docs](https://nnsight.net/documentation/)
- [NDIF Info](https://ndif.us/)
- [NDIF Status (deployed models)](https://nnsight.net/status/)
- [Community Forum](https://discuss.ndif.us/) (unverified as of 2026-12-01)

### Papers
- [NNsight and NDIF Paper](https://arxiv.org/abs/2407.14561) - Fiotto-Kaufman et al. (ICLR 2025)

## Architecture Support

nnsight works with any PyTorch model:
- **Transformers**: GPT-2, LLaMA, Mistral, etc.
- **State Space Models**: Mamba
- **Vision Models**: ViT, CLIP
- **Custom architectures**: Any nn.Module

The key is knowing the module structure to access the right components.

Sources: adapted from Orchestra-Research/AI-Research-SKILLs `04-mechanistic-interpretability/nnsight` (MIT); APIs updated to nnsight 0.8.4 against its source on 2026-12-01.
