# SAELens API Reference

## SAE Class

The core class representing a Sparse Autoencoder.

### Loading Pre-trained SAEs

```python
from sae_lens import SAE

# From official releases (SAELens 6: returns only the SAE)
sae = SAE.from_pretrained(
    release="gpt2-small-res-jb",
    sae_id="blocks.8.hook_resid_pre",
    device="cuda"
)

# Config dict and feature sparsity as well (the SAELens <= 5 return value)
sae, cfg_dict, sparsity = SAE.from_pretrained_with_cfg_and_sparsity(
    release="gpt2-small-res-jb",
    sae_id="blocks.8.hook_resid_pre",
    device="cuda"
)

# From HuggingFace (a repo with the `saelens` tag)
sae = SAE.from_pretrained(
    release="username/repo-name",
    sae_id="path/to/sae",
    device="cuda"
)

# From local disk
sae = SAE.load_from_disk("/path/to/sae", device="cuda")
```

### SAE Attributes

| Attribute | Shape | Description |
|-----------|-------|-------------|
| `W_enc` | [d_in, d_sae] | Encoder weights |
| `W_dec` | [d_sae, d_in] | Decoder weights |
| `b_enc` | [d_sae] | Encoder bias |
| `b_dec` | [d_in] | Decoder bias |
| `cfg` | SAEConfig | Configuration object |

### Core Methods

#### encode()

```python
# Encode activations to sparse features
features = sae.encode(activations)
# Input: [batch, pos, d_in]
# Output: [batch, pos, d_sae]
```

#### decode()

```python
# Reconstruct activations from features
reconstructed = sae.decode(features)
# Input: [batch, pos, d_sae]
# Output: [batch, pos, d_in]
```

#### forward()

```python
# Full forward pass (encode + decode)
reconstructed = sae(activations)
# Returns reconstructed activations
```

#### save_model()

```python
sae.save_model("/path/to/save")
```

---

## SAEConfig

Configuration class for the SAE itself. In SAELens 6 the training context (source model, hook, ...) moved to `sae.cfg.metadata`.

### Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `d_in` | int | Input dimension (model's d_model) |
| `d_sae` | int | SAE hidden dimension |
| `architecture()` | classmethod | "standard", "gated", "jumprelu", "topk", ... |
| `apply_b_dec_to_input` | bool | Whether `b_dec` is applied to the input |
| `normalize_activations` | str | Normalization method |
| `reshape_activations` | str | "none" or "hook_z" |
| `dtype` | str | Data type |
| `device` | str | Device |
| `metadata` | SAEMetadata | `model_name`, `hook_name`, `context_size`, `model_from_pretrained_kwargs`, ... |

### Accessing Config

```python
print(sae.cfg.d_in)               # 768 for GPT-2 small
print(sae.cfg.d_sae)              # e.g., 24576 (32x expansion)
print(sae.cfg.metadata.hook_name) # e.g., "blocks.8.hook_resid_pre" (sae.cfg.hook_name no longer exists)
```

---

## LanguageModelSAERunnerConfig

Comprehensive configuration for training SAEs.

### Example Configuration

```python
from sae_lens import LanguageModelSAERunnerConfig, StandardTrainingSAEConfig, LoggingConfig

cfg = LanguageModelSAERunnerConfig(
    # Model and hook (the layer is read from hook_name; there is no hook_layer)
    model_name="gpt2",
    hook_name="blocks.8.hook_resid_pre",

    # SAE architecture and sparsity: a nested, architecture-specific config
    sae=StandardTrainingSAEConfig(  # or GatedTrainingSAEConfig, TopKTrainingSAEConfig, ...
        d_in=768,
        d_sae=768 * 8,          # Expansion factor 8
        l1_coefficient=8e-5,    # scale unverified as of 2026-12-01
        lp_norm=1.0,
        l1_warm_up_steps=1000,
    ),

    # Training hyperparameters
    lr=4e-4,
    lr_scheduler_name="constant",
    lr_warm_up_steps=500,

    # Dead-feature tracking
    feature_sampling_window=1000,
    dead_feature_window=5000,
    dead_feature_threshold=1e-8,

    # Data
    dataset_path="monology/pile-uncopyrighted",
    streaming=True,
    context_size=128,

    # Batch sizes
    train_batch_size_tokens=4096,
    store_batch_size_prompts=16,
    n_sequences_in_buffer=64,   # n_batches_in_buffer is a deprecated alias

    # Training duration
    training_tokens=100_000_000,

    # Logging: W&B is opt-in (LoggingConfig defaults to log_to_wandb=True, so set it explicitly)
    logger=LoggingConfig(
        log_to_wandb=False,     # True only if the human asks
        wandb_project="sae-training",
        wandb_log_frequency=100,
    ),

    # Checkpointing
    checkpoint_path="checkpoints",
    n_checkpoints=5,

    # Hardware
    device="cuda",
    dtype="float32",
)
```

### Key Parameters Explained

#### Architecture Parameters

SAELens 6 removed `architecture`, `expansion_factor`, `activation_fn`, `activation_fn_kwargs`, `hook_layer` and ghost grads from the runner config. The class of the nested `sae=` config chooses the architecture:

| Config class (field `sae=`) | Architecture-specific fields |
|-----------|-------------|
| `StandardTrainingSAEConfig` | `l1_coefficient`, `lp_norm`, `l1_warm_up_steps` |
| `GatedTrainingSAEConfig` | `l1_coefficient`, `l1_warm_up_steps` |
| `TopKTrainingSAEConfig` | `k` (default 100), `aux_loss_coefficient` |
| `BatchTopKTrainingSAEConfig` | `k` (default 100) |
| `JumpReLUTrainingSAEConfig` | `l0_coefficient`, `l0_warm_up_steps`, `jumprelu_bandwidth`, `jumprelu_init_threshold` |

All of them take `d_in`, `d_sae` (the hidden dimension) and `normalize_activations`.

#### Sparsity Parameters

| Parameter | Description |
|-----------|-------------|
| `l1_coefficient` | L1 penalty weight (higher = sparser); in the nested SAE config |
| `l1_warm_up_steps` | Steps to ramp up L1 penalty; in the nested SAE config |
| `aux_loss_coefficient` | TopK auxiliary loss that revives dead latents (ghost grads were removed) |
| `dead_feature_threshold` | Activation threshold for "dead" |
| `dead_feature_window` | Steps to check for dead features |

#### Learning Rate Parameters

| Parameter | Description |
|-----------|-------------|
| `lr` | Base learning rate |
| `lr_scheduler_name` | "constant", "cosineannealing", etc. |
| `lr_warm_up_steps` | LR warmup steps |
| `lr_decay_steps` | Steps for LR decay |

---

## LanguageModelSAETrainingRunner

Main class for executing training. `SAETrainingRunner` still works as a deprecated alias. If your project keeps run records, record the run before launching it.

### Basic Training

```python
from sae_lens import LanguageModelSAETrainingRunner, LanguageModelSAERunnerConfig

cfg = LanguageModelSAERunnerConfig(...)
runner = LanguageModelSAETrainingRunner(cfg)
sae = runner.run()                       # returns the trained SAE (no metrics attribute)
sae.save_inference_model("/path/to/save")
```

### Accessing Training Metrics

```python
# With W&B enabled (opt-in), the trainer logs:
# - metrics/l0: Average active features
# - metrics/explained_variance: Reconstruction quality
# - losses/mse_loss, losses/l1_loss: Reconstruction and sparsity losses
# - sparsity/dead_features: Count of dead features
# sae_lens.run_evals returns grouped metrics, e.g.
# model_performance_preservation -> ce_loss_score, model_behavior_preservation -> kl_div_score,
# reconstruction_quality -> explained_variance, sparsity -> l0
```

---

## ActivationsStore

Manages activation collection and batching.

### Basic Usage

```python
from sae_lens import ActivationsStore

store = ActivationsStore.from_sae(
    model=model,
    sae=sae,
    dataset="monology/pile-uncopyrighted",  # required: HF dataset or its path
    store_batch_size_prompts=8,
    train_batch_size_tokens=4096,
    n_sequences_in_buffer=32,               # n_batches_in_buffer is a deprecated alias
    device="cuda",
)

# Get a batch of activations
activations = store.next_batch()

# Get a batch of token ids
tokens = store.get_batch_tokens()
```

---

## SAETransformerBridge

Integration of SAEs with TransformerLens models. `SAETransformerBridge` wraps TransformerLens' `TransformerBridge` (transformer-lens 3.0+); it is the class to use with transformer-lens 4.x, which removed `HookedTransformer`. `HookedSAETransformer` has the same SAE methods but needs transformer-lens<4.

### Basic Usage

```python
from sae_lens import SAETransformerBridge

# Load the model with the processing the SAE was trained on
model = SAETransformerBridge.boot_transformers(
    "gpt2", **(sae.cfg.metadata.model_from_pretrained_kwargs or {})
)
model.add_sae(sae)          # attached until reset_saes()
output = model(tokens)
model.reset_saes()

# Run with SAE in the loop (attached for this call only)
output = model.run_with_saes(tokens, saes=[sae])

# Cache with SAE activations
output, cache = model.run_with_cache_with_saes(tokens, saes=[sae])
```

---

## SAE Architectures

Pass one of these as `LanguageModelSAERunnerConfig(..., sae=sae_cfg)`. The SAELens docs mark Standard and TopK as legacy and BatchTopK and JumpReLU as state-of-the-art.

### Standard (ReLU + L1)

```python
from sae_lens import StandardTrainingSAEConfig

sae_cfg = StandardTrainingSAEConfig(
    d_in=768, d_sae=768 * 8,
    l1_coefficient=8e-5,  # scale unverified as of 2026-12-01
)
```

### Gated

```python
from sae_lens import GatedTrainingSAEConfig

sae_cfg = GatedTrainingSAEConfig(d_in=768, d_sae=768 * 8)
```

### TopK

```python
from sae_lens import TopKTrainingSAEConfig

sae_cfg = TopKTrainingSAEConfig(
    d_in=768, d_sae=768 * 8,
    k=50,  # Exactly 50 active features
)
```

### BatchTopK

```python
from sae_lens import BatchTopKTrainingSAEConfig

sae_cfg = BatchTopKTrainingSAEConfig(d_in=768, d_sae=768 * 8, k=50)  # saved as JumpReLU for inference
```

### JumpReLU (State-of-the-art)

```python
from sae_lens import JumpReLUTrainingSAEConfig

sae_cfg = JumpReLUTrainingSAEConfig(d_in=768, d_sae=768 * 8, l0_coefficient=1.0)
```

---

## Utility Functions

### Upload to HuggingFace

Publish only when the human asks. `upload_saes_to_huggingface` has no privacy or token argument: it creates a missing repo with `create_repo(hf_repo_id)` defaults, so create the repo as private first. Authentication comes from your Hugging Face login or the `HF_TOKEN` environment variable.

```python
from huggingface_hub import create_repo
from sae_lens import upload_saes_to_huggingface

create_repo("username/my-saes", private=True, exist_ok=True)
upload_saes_to_huggingface(
    {"blocks.8.hook_resid_pre": sae},  # SAE id -> SAE (or path to a saved SAE)
    hf_repo_id="username/my-saes",
)
```

### Neuronpedia Integration

```python
# Features can be viewed on Neuronpedia
# URL format: neuronpedia.org/{model}/{layer}-{sae_type}/{feature_id}
# Example: neuronpedia.org/gpt2-small/8-res-jb/1234
```
