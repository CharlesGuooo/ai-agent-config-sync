# TransformerLens API Reference

## TransformerBridge

The core class for mechanistic interpretability, wrapping Hugging Face transformer models with hooks on every activation. It replaces `HookedTransformer`, which TransformerLens 4.0 removed.

### Loading Models

```python
import torch
from transformer_lens.model_bridge import TransformerBridge

# Basic loading (Hugging Face id)
model = TransformerBridge.boot_transformers("gpt2")
model.enable_compatibility_mode()  # HookedTransformer-equivalent weight processing

# With specific device/dtype
model = TransformerBridge.boot_transformers(
    "gpt2-medium",
    device="cuda",
    dtype=torch.float16
)

# Gated models (LLaMA, Mistral): export HF_TOKEN in your shell first (never hardcode it)
model = TransformerBridge.boot_transformers("meta-llama/Llama-2-7b-hf")
```

### boot_transformers() Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model_name` | str | required | Hugging Face model id (legacy aliases such as `gpt2-small` are deprecated) |
| `device` | str | None | Target device (chosen automatically if None; exclusive with `device_map`) |
| `dtype` | torch.dtype | torch.float32 | Model precision |
| `tokenizer` | tokenizer | None | Pre-initialized tokenizer |
| `n_devices` / `device_map` / `max_memory` | | None | Multi-GPU placement |
| `revision` / `checkpoint_index` / `checkpoint_value` | | None | Specific revision or training checkpoint |

### enable_compatibility_mode() Flags

The bridge loads raw Hugging Face weights. `model.enable_compatibility_mode()` applies the weight processing that `HookedTransformer.from_pretrained` used by default. Call it once, after booting.

| Flag | Default | Description |
|------|---------|-------------|
| `fold_ln` | True | Fold LayerNorm weights into subsequent layers |
| `center_writing_weights` | True | Center residual stream writer means |
| `center_unembed` | True | Center unembedding weights |
| `fold_value_biases` | True | Fold value biases into the output bias |
| `refactor_factored_attn_matrices` | False | Refactor the QK and OV matrices |
| `no_processing` | False | Compatibility-mode forward without any weight processing |

### Weight Matrices

| Property | Shape | Description |
|----------|-------|-------------|
| `W_E` | [d_vocab, d_model] | Token embedding matrix |
| `W_U` | [d_model, d_vocab] | Unembedding matrix |
| `W_pos` | [n_ctx, d_model] | Positional embedding |
| `W_Q` | [n_layers, n_heads, d_model, d_head] | Query weights |
| `W_K` | [n_layers, n_heads, d_model, d_head] | Key weights |
| `W_V` | [n_layers, n_heads, d_model, d_head] | Value weights |
| `W_O` | [n_layers, n_heads, d_head, d_model] | Output weights |
| `W_in` | [n_layers, d_model, d_mlp] | MLP input weights |
| `W_out` | [n_layers, d_mlp, d_model] | MLP output weights |

Without `enable_compatibility_mode()` these properties return the raw Hugging Face weights.

### Core Methods

#### forward()

```python
logits = model(tokens)
logits = model(tokens, return_type="logits")
loss = model(tokens, return_type="loss")
logits, loss = model(tokens, return_type="both")
```

Parameters:
- `input`: Token tensor or string
- `return_type`: "logits", "loss", "both", or None
- `prepend_bos`: Whether to prepend BOS token
- `start_at_layer`: Start execution from specific layer
- `stop_at_layer`: Stop execution at specific layer

#### run_with_cache()

```python
logits, cache = model.run_with_cache(tokens)

# Selective caching (saves memory)
logits, cache = model.run_with_cache(
    tokens,
    names_filter=lambda name: "resid_post" in name
)

# Cache on CPU
logits, cache = model.run_with_cache(tokens, device="cpu")
```

#### run_with_hooks()

```python
def my_hook(activation, hook):
    # Modify activation
    activation[:, :, 0] = 0
    return activation

logits = model.run_with_hooks(
    tokens,
    fwd_hooks=[("blocks.5.hook_resid_post", my_hook)]
)
```

#### generate()

```python
output = model.generate(
    tokens,
    max_new_tokens=50,
    temperature=0.7,
    top_k=40,
    top_p=0.9,
    freq_penalty=1.0,
    use_past_kv_cache=True
)

# generate() has no fwd_hooks argument; attach hooks with the context manager
with model.hooks(fwd_hooks=[("blocks.5.hook_resid_post", my_hook)]):
    output = model.generate(tokens, max_new_tokens=50)
```

### Tokenization Methods

```python
# String to tokens
tokens = model.to_tokens("Hello world")  # [1, seq_len]
tokens = model.to_tokens("Hello", prepend_bos=False)

# Tokens to string
text = model.to_string(tokens)

# Get string tokens (for debugging)
str_tokens = model.to_str_tokens("Hello world")
# ['<|endoftext|>', 'Hello', ' world']

# Single token validation
token_id = model.to_single_token(" Paris")  # Returns int or raises error
```

### Hook Management

```python
# Temporary hooks, removed when the block exits
with model.hooks(fwd_hooks=[("blocks.0.hook_resid_post", my_hook)]):
    logits = model(tokens)

# Persistent hook (stays until reset_hooks())
model.add_hook("blocks.0.hook_resid_post", my_hook)

# Permanent hook (survives reset_hooks() unless including_permanent=True)
model.add_hook("blocks.0.hook_resid_post", my_hook, is_permanent=True)

# Clear hooks (there is no remove_hook method)
model.reset_hooks()                          # non-permanent hooks
model.reset_hooks(including_permanent=True)  # all hooks
```

---

## ActivationCache

Stores and provides access to all activations from a forward pass.

### Accessing Activations

```python
logits, cache = model.run_with_cache(tokens)

# By name and layer
residual = cache["resid_post", 5]
attention = cache["pattern", 3]
mlp_out = cache["mlp_out", 7]

# Full name string
residual = cache["blocks.5.hook_resid_post"]
```

### Cache Keys

| Key Pattern | Shape | Description |
|-------------|-------|-------------|
| `hook_embed` | [batch, pos, d_model] | Token embeddings |
| `hook_pos_embed` | [batch, pos, d_model] | Positional embeddings |
| `resid_pre, layer` | [batch, pos, d_model] | Residual before attention |
| `resid_mid, layer` | [batch, pos, d_model] | Residual after attention |
| `resid_post, layer` | [batch, pos, d_model] | Residual after MLP |
| `attn_out, layer` | [batch, pos, d_model] | Attention output |
| `mlp_out, layer` | [batch, pos, d_model] | MLP output |
| `pattern, layer` | [batch, head, q_pos, k_pos] | Attention pattern (post-softmax) |
| `attn_scores, layer` | [batch, head, q_pos, k_pos] | Attention scores (pre-softmax) |
| `q, layer` | [batch, pos, head, d_head] | Query vectors |
| `k, layer` | [batch, pos, head, d_head] | Key vectors |
| `v, layer` | [batch, pos, head, d_head] | Value vectors |
| `z, layer` | [batch, pos, head, d_head] | Attention output per head |

### Analysis Methods

#### decompose_resid()

Decomposes residual stream into component contributions:

```python
components, labels = cache.decompose_resid(
    layer=5,
    return_labels=True,
    mode="attn"  # or "mlp" or "all"
)
```

#### accumulated_resid()

Get accumulated residual at each layer (for Logit Lens):

```python
accumulated = cache.accumulated_resid(
    layer=None,  # All layers
    incl_mid=False,
    apply_ln=True  # Apply final LayerNorm
)
```

#### logit_attrs()

Calculate logit attribution for components:

```python
attrs = cache.logit_attrs(
    residual_stack,
    tokens=target_tokens,
    incorrect_tokens=incorrect_tokens
)
```

#### stack_head_results()

Stack attention head outputs:

```python
head_results = cache.stack_head_results(
    layer=-1,  # All layers
    pos_slice=None  # All positions
)
# Shape: [n_layers * n_heads, batch, pos, d_model]  ("(layer head)" flattened)
```

### Utility Methods

```python
# Move cache to device
cache = cache.to("cpu")

# Remove batch dimension (for batch_size=1)
cache = cache.remove_batch_dim()

# Get all keys
keys = cache.keys()

# Iterate
for name, activation in cache.items():
    print(name, activation.shape)
```

---

## HookPoint

The fundamental hook mechanism wrapping every activation.

### Hook Function Signature

```python
def hook_fn(activation: torch.Tensor, hook: HookPoint) -> torch.Tensor:
    """
    Args:
        activation: Current activation value
        hook: The HookPoint object (has .name attribute)

    Returns:
        Modified activation (or None to keep original)
    """
    # Modify activation
    return activation
```

### Common Hook Patterns

```python
# Zero ablation
def zero_hook(act, hook):
    act[:, :, :] = 0
    return act

# Mean ablation
def mean_hook(act, hook):
    act[:, :, :] = act.mean(dim=0, keepdim=True)
    return act

# Patch from cache
def patch_hook(act, hook):
    act[:, 5, :] = clean_cache[hook.name][:, 5, :]
    return act

# Add steering vector
def steer_hook(act, hook):
    act += 0.5 * steering_vector
    return act
```

---

## Utility Functions

### patching module

```python
from transformer_lens import patching

# Generic activation patching
results = patching.generic_activation_patch(
    model=model,
    corrupted_tokens=corrupted,
    clean_cache=clean_cache,
    patching_metric=metric_fn,
    patch_setter=patch_fn,
    activation_name="resid_post",
    index_axis_names=("layer", "pos")
)
```

### FactoredMatrix

Efficient operations on factored weight matrices:

```python
from transformer_lens import FactoredMatrix

# QK circuit
QK = FactoredMatrix(model.W_Q[layer], model.W_K[layer].transpose(-2, -1))

# OV circuit
OV = FactoredMatrix(model.W_V[layer], model.W_O[layer])

# Get full matrix
full = QK.AB

# SVD decomposition
U, S, V = QK.svd()
```

---

## Configuration

### TransformerBridgeConfig

`from transformer_lens.config import TransformerBridgeConfig` (replaces `HookedTransformerConfig`). Key configuration attributes:

| Attribute | Description |
|-----------|-------------|
| `n_layers` | Number of transformer layers |
| `n_heads` | Number of attention heads |
| `d_model` | Model dimension |
| `d_head` | Head dimension |
| `d_mlp` | MLP hidden dimension |
| `d_vocab` | Vocabulary size |
| `n_ctx` | Maximum context length |
| `act_fn` | Activation function name |
| `normalization_type` | "LN" or "LNPre" |

Access via:
```python
model.cfg.n_layers
model.cfg.d_model
```
