# nnsight API Reference

## TransformersModel

Main class for wrapping Hugging Face models with intervention capabilities. `LanguageModel` still works but is a deprecated alias (since 0.8) for `TransformersModel(repo_id, task="text-generation")`.

### Loading Models

```python
import torch
from nnsight import TransformersModel

# Basic loading
model = TransformersModel("openai-community/gpt2", task="text-generation", device_map="auto")

# Larger models
model = TransformersModel("meta-llama/Llama-3.1-8B", task="text-generation", device_map="auto")

# With a specific dtype (the transformers 4 spelling torch_dtype is still accepted)
model = TransformersModel(
    "gpt2",
    task="text-generation",
    device_map="auto",
    dtype=torch.float16,
)
```

### Model Attributes

```python
# Access underlying HuggingFace model
model._module

# The tokenizer
model.tokenizer

# Model config
model._module.config
```

---

## Tracing Context

The `trace()` method runs one forward pass with your code interleaved.

### Basic Tracing

```python
with model.trace("Hello world") as tracer:
    # The block runs alongside the forward pass, on real tensors
    hidden = model.transformer.h[5].output.save()
    logits = model.output.logits.save()

# After the block, saved values are available
print(hidden.shape)
```

### Tracing Parameters

```python
with model.trace(
    prompt,                    # Input text, list of texts, token ids or tensors
    remote=False,              # True runs on NDIF (sends prompts, code and saved values off the machine)
) as tracer:
    ...
# Other keyword arguments are passed to the model's forward().
# For shapes without running the model, use `with model.scan(prompt):`.
```

### Remote Execution

```python
# Same code works remotely: prompts and saved activations go to NDIF, and it needs an
# NDIF key the human provides. The model id must match an NDIF deployment
# (e.g. "openai-community/gpt2").
with model.trace("Hello", remote=True) as tracer:
    hidden = model.transformer.h[5].output.save()
```

---

## Values Inside a Trace

Inside a tracing context, module accesses return the real runtime values (tensors, or tuples for attention modules), not proxies.

### Accessing Values

```python
with model.trace("Hello") as tracer:
    # Read modules in forward order: block 5's attention runs before block 5's output
    attention = model.transformer.h[5].attn.output   # tuple: (attn_output, attn_weights or None)
    layer_output = model.transformer.h[5].output     # tensor [batch, seq, hidden]

    # Ordinary PyTorch operations
    mean = layer_output.mean(dim=-1)
    normed = layer_output / layer_output.norm()
```

### Saving Values

```python
with model.trace("Hello") as tracer:
    # Must call .save() to access after context
    hidden = model.transformer.h[5].output.save()

# hidden is the tensor itself (there is no .value)
print(hidden.shape)
```

### Modifying Values

```python
with model.trace("Hello") as tracer:
    # In-place modification
    model.transformer.h[5].output[:] = 0

    # Replace with computed value
    model.transformer.h[5].output[:] = some_tensor

    # Arithmetic modification
    model.transformer.h[5].output[:] *= 0.5
    model.transformer.h[5].output[:] += steering_vector
```

### Tensor Operations

```python
with model.trace("Hello") as tracer:
    h = model.transformer.h[5].output

    # Indexing
    first_token = h[:, 0, :]
    last_token = h[:, -1, :]

    # PyTorch operations
    mean = h.mean(dim=-1)
    norm = h.norm()
    transposed = h.transpose(1, 2)

    # Save results (bind the saved value to a name, or it doesn't come back)
    mean = mean.save()
```

---

## Module Access Patterns

### GPT-2 Structure

```python
with model.trace("Hello") as tracer:
    # Embeddings
    embed = model.transformer.wte.output.save()
    pos_embed = model.transformer.wpe.output.save()

    # Attention (returns a tuple; [0] is the attention output)
    attn_out = model.transformer.h[5].attn.output[0].save()

    # MLP
    mlp_out = model.transformer.h[5].mlp.output.save()

    # Layer outputs (a plain tensor; read after the block's submodules)
    layer_out = model.transformer.h[5].output.save()

    # Final output
    logits = model.output.logits.save()
```

### LLaMA Structure

```python
with model.trace("Hello") as tracer:
    # Embeddings
    embed = model.model.embed_tokens.output.save()

    # Attention (returns a tuple; [0] is the attention output)
    attn_out = model.model.layers[10].self_attn.output[0].save()

    # MLP
    mlp_out = model.model.layers[10].mlp.output.save()

    # Layer outputs (a plain tensor; read after the layer's submodules)
    layer_out = model.model.layers[10].output.save()

    # Final output
    logits = model.output.logits.save()
```

### Finding Module Names

```python
# Print model structure
print(model)

# Or iterate
for name, module in model._module.named_modules():
    print(name)
```

---

## Multiple Prompts (invoke)

Process multiple prompts in a single trace.

### Basic Usage

```python
with model.trace() as tracer:
    with tracer.invoke("First prompt"):
        hidden1 = model.transformer.h[5].output.save()

    with tracer.invoke("Second prompt"):
        hidden2 = model.transformer.h[5].output.save()
```

### Cross-Prompt Intervention

```python
with model.trace() as tracer:
    # A write that uses another invoke's value needs a barrier
    # (otherwise the write reads cat_hidden before it exists)
    barrier = tracer.barrier(2)

    # Get activations from first prompt
    with tracer.invoke("The cat sat on the"):
        cat_hidden = model.transformer.h[6].output.clone()
        barrier()

    # Inject into second prompt
    with tracer.invoke("The dog ran through the"):
        barrier()
        model.transformer.h[6].output[:] = cat_hidden
        output = model.output.logits.save()
```

---

## Generation

Generate text with interventions. `model.generate(...)` is its own tracing context; the generated token ids (prompt included) are on `tracer.result`.

### Basic Generation

```python
with model.generate("Once upon a time", max_new_tokens=50, min_new_tokens=50) as tracer:
    for step in tracer.iter[:50]:
        # Intervention at every generation step
        model.transformer.h[5].output[:] *= 1.2
    output = tracer.result.save()

print(model.tokenizer.decode(output[0]))
```

`tracer.all()` is shorthand for `tracer.iter[:]`. A loop that asks for more steps than the run makes is cut short and the statements after it are dropped, so bound the loop and hold the run to it with `min_new_tokens`. In 0.8 the `with tracer.all():` block form, `model.all()` and `model.generator.output` are deprecated.

---

## Gradients

Access gradients for analysis (not available on vLLM; works locally and on NDIF).

```python
with model.trace("The quick brown fox") as tracer:
    hidden = model.transformer.h[5].output

    logits = model.output.logits
    target_token = model.tokenizer.encode(" jumps")[0]
    loss = -logits[0, -1, target_token]

    # The backward pass runs interleaved with this block; read .grad inside it
    with loss.backward():
        grad = hidden.grad.clone().save()

# Access gradient
print(grad.shape)
```

---

## NDIF Remote Execution

Remote runs send your prompts, intervention code and saved activations to NDIF's servers.

### Setup

The human provides the NDIF API key; never hardcode or print it.

```python
# Environment variable, read when nnsight is imported (set it in the shell before
# starting Python):  export NDIF_API_KEY=...
# Or run `nnsight login` once per machine (prompts without echoing the key).

# Or configure directly, with a key the human types in (persisted to nnsight's user config)
from getpass import getpass
from nnsight import CONFIG
CONFIG.set_default_api_key(getpass("NDIF API key: "))
```

### Using Remote

```python
model = TransformersModel("meta-llama/Llama-3.1-70B", task="text-generation")

with model.trace("Hello", remote=True) as tracer:
    hidden = model.model.layers[40].output.save()
    logits = model.output.logits.save()

# Results returned from NDIF
print(hidden.shape)
```

### Sessions (Batching Requests)

```python
with model.session(remote=True) as session:
    with model.trace("First prompt"):
        h1 = model.model.layers[20].output.save()

    with model.trace("Second prompt"):
        h2 = model.model.layers[20].output.save()

# Both run in single NDIF request (put remote=True on the session, not the inner traces)
```

---

## Utility Methods

### Early Stopping

```python
with model.trace("Hello") as tracer:
    hidden = model.transformer.h[5].output.save()
    tracer.stop()  # Don't run remaining layers
```

### Shape Checking

```python
import nnsight

# Shapes without real compute (fake tensors, no weights loaded); there is no validate= flag
with model.scan("Hello"):
    dim = nnsight.save(model.transformer.h[5].output.shape[-1])
```

### Module Access Result

```python
with model.trace("Hello") as tracer:
    # The traced call's return value; read it last and save it
    result = tracer.result.save()
```

---

## Common Module Paths

| Model | Embeddings | Layers | Attention | MLP |
|-------|------------|--------|-----------|-----|
| GPT-2 | `transformer.wte` | `transformer.h[i]` | `transformer.h[i].attn` | `transformer.h[i].mlp` |
| LLaMA | `model.embed_tokens` | `model.layers[i]` | `model.layers[i].self_attn` | `model.layers[i].mlp` |
| Mistral | `model.embed_tokens` | `model.layers[i]` | `model.layers[i].self_attn` | `model.layers[i].mlp` |
