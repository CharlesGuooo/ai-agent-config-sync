# TransformerLens Reference Documentation

This directory contains comprehensive reference materials for TransformerLens.

## Contents

- [api.md](api.md) - Complete API reference for TransformerBridge, ActivationCache, and HookPoints
- [tutorials.md](tutorials.md) - Step-by-step tutorials for common interpretability workflows

## Quick Links

- **Official Documentation**: https://transformerlensorg.github.io/TransformerLens/
- **GitHub Repository**: https://github.com/TransformerLensOrg/TransformerLens
- **TransformerBridge Models**: https://transformerlensorg.github.io/TransformerLens/generated/transformer_bridge_models.html

## Installation

```bash
pip install "transformer-lens>=4.4"   # Python 3.10+; HookedTransformer was removed in 4.0
```

## Basic Usage

```python
from transformer_lens.model_bridge import TransformerBridge

# Load model, with HookedTransformer-equivalent weight processing
model = TransformerBridge.boot_transformers("gpt2")
model.enable_compatibility_mode()

# Run with activation caching
tokens = model.to_tokens("Hello world")
logits, cache = model.run_with_cache(tokens)

# Access activations
residual = cache["resid_post", 5]  # Layer 5 residual stream
attention = cache["pattern", 3]    # Layer 3 attention patterns
```

## Key Concepts

### HookPoints
Every activation in the transformer has a HookPoint wrapper, enabling:
- Reading activations via `run_with_cache()`
- Modifying activations via `run_with_hooks()`

### Activation Cache
The `ActivationCache` stores all intermediate activations with helper methods for:
- Residual stream decomposition
- Logit attribution
- Layer-wise analysis

### Supported Models (140+ architectures)
GPT-2, LLaMA, Mistral, Pythia, GPT-Neo, OPT, Gemma, Phi, and more (15,000+ Hugging Face models; pass Hugging Face ids).
