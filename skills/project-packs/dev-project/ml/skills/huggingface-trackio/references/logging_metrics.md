# Logging Metrics with Trackio

**Trackio** is a lightweight, free experiment tracking library from Hugging Face. It provides a wandb-compatible API for logging metrics with local-first design.

- **GitHub**: [gradio-app/trackio](https://github.com/gradio-app/trackio)
- **Docs**: [huggingface.co/docs/trackio](https://huggingface.co/docs/trackio/index)

## Installation

```bash
pip install trackio
# or
uv pip install trackio
```

## Core API

### Basic Usage

```python
import trackio

# Initialize a run
trackio.init(
    project="my-project",
    config={"learning_rate": 0.001, "epochs": 10}
)

# Log metrics during training
for epoch in range(10):
    loss = train_epoch()
    trackio.log({"loss": loss, "epoch": epoch})

# Finalize the run
trackio.finish()
```

### Key Functions

| Function | Purpose |
|----------|---------|
| `trackio.init(...)` | Start a new tracking run |
| `trackio.log(dict)` | Log metrics (called repeatedly during training) |
| `trackio.finish()` | Finalize run and ensure all metrics are saved |
| `trackio.show()` | Launch the local dashboard |
| `trackio.sync(...)` | Sync local project to HF Space |

## trackio.init() Parameters

```python
trackio.init(
    project="my-project",           # Project name (groups runs together)
    name="run-name",                # Optional: name for this specific run
    config={...},                   # Hyperparameters and config to log
    space_id="username/trackio",    # Optional, only on request: sync to an HF Space
    private=True,                   # Always set with space_id: an auto-created Space is
                                    #   PUBLIC by default (unless your org defaults to private)
    bucket_id="username/my-bucket", # Optional: pin the HF Bucket used for metric storage.
                                    #   Default: auto-derived from space_id
    group="experiment-group",       # Optional: group related runs
)
```

## Local vs Remote Dashboard

### Local (Default)

By default, trackio stores metrics in a local SQLite database (one file per project, in `$TRACKIO_DIR` if set, else `$HF_HOME/trackio`, i.e. `~/.cache/huggingface/trackio`) and runs the dashboard locally:

```python
trackio.init(project="my-project")
# ... training ...
trackio.finish()

# Launch local dashboard
trackio.show()
```

Or from terminal:
```bash
trackio show --project my-project
```

### Remote (HF Space)

Pass `space_id` only when the human asks for a Space, or when the run is on a machine whose disk is lost when it stops. Always pass `private=True` with it:

```python
trackio.init(
    project="my-project",
    space_id="username/trackio",  # Auto-creates Space if it doesn't exist
    private=True,                 # Spaces are PUBLIC by default; public only on explicit request
)
```

⚠️ **For remote training** (cloud GPUs, HF Jobs, etc.): local storage is lost when the instance terminates, so sync to a private Space (or copy the local database off the machine before it stops). An auto-created Space is public by default (unless your org's default is private), and `private=True` is ignored if the Space already exists: check its visibility first.

How Space logging works: the Space runs the Trackio dashboard, and its SQLite database lives in a Hugging Face Bucket that `trackio.init` creates next to it (normally `<space_id>-bucket`; pin it with `bucket_id=`). `private=True` makes both the Space and that auto-created bucket private, but only when they are created. To make an existing Space and its bucket private:

```python
from huggingface_hub import HfApi

api = HfApi()
api.update_repo_settings("username/trackio", private=True, repo_type="space")
api.update_bucket_settings("username/trackio-bucket", private=True)  # the bucket the Space uses
```

**Static Spaces can never be private.** `trackio.sync(..., sdk="static")`, `trackio sync --sdk static` and `trackio.freeze()` publish a read-only snapshot that runs in the browser, so its data must be public; trackio raises an error if you pass `private=True`. Never use them for project data unless the human wants it public.

### Sync Local to Remote

Sync existing local projects to a Space (only on request, and private):

```python
trackio.sync(project="my-project", space_id="username/my-experiments", private=True)
```

## wandb Compatibility

Trackio is API-compatible with wandb. Drop-in replacement:

```python
import trackio as wandb

wandb.init(project="my-project")
wandb.log({"loss": 0.5})
wandb.finish()
```

## TRL Integration

When using TRL trainers (or any `transformers` `Trainer`), set `report_to="trackio"` and configure Trackio through the training arguments:

```python
from trl import SFTConfig, SFTTrainer

config = SFTConfig(
    output_dir="./output",
    report_to="trackio",             # the Trainer's Trackio callback calls trackio.init() itself
    project="sft-training",          # Trackio project (default: "huggingface")
    run_name="qwen-capybara-lr2e5",  # Trackio run name
    trackio_space_id=None,           # local only; a Space only on request: "username/trackio" + hub_private_repo=True
    trackio_static_space_id=False,   # never sync a (always public) static Space on Hub pushes or after training
    # ... other config
)

trainer = SFTTrainer(model=model, args=config, ...)
trainer.train()  # the callback logs the training args and model config, and finishes the run at the end
```

Do not call `trackio.init()` yourself before `trainer.train()`: the callback calls `trackio.init(project=args.project, name=args.run_name, space_id=args.trackio_space_id, private=args.hub_private_repo, ...)`, and `trackio.init` finishes any run already open, so a manual run (with its project, Space, `private` and `group`) is replaced. The training arguments have no `group` field.

Space and privacy settings in the training arguments (`transformers` 5.24.1):

- `trackio_space_id`: `None` logs locally. In `transformers` 4.57–5.5 it defaults to `"trackio"`, a Space under your user that is public unless `hub_private_repo=True`, so pass `None` explicitly there.
- `hub_private_repo=True`: makes a requested Space private (and any model repo the Trainer pushes).
- `trackio_static_space_id=False` (field exists from `transformers` 5.6): set it in any config that pushes to the Hub and reports to Trackio. Otherwise each Trainer Hub push syncs a public static Space named `<project>-static-<suffix>`, and a Gradio Space is frozen to a public static copy after training; with `hub_private_repo=True` that sync raises an error instead and stops training at the first checkpoint push.

## What Gets Logged

With TRL/Transformers integration, trackio automatically captures:
- Training loss
- Learning rate
- Eval metrics
- Training throughput

For manual logging, log any numeric metrics:

```python
trackio.log({
    "train_loss": 0.5,
    "train_accuracy": 0.85,
    "val_loss": 0.4,
    "val_accuracy": 0.88,
    "epoch": 1
})
```

## Grouping Runs

Use `group` to organize related experiments in the dashboard sidebar:

```python
# Group by experiment type
trackio.init(project="my-project", name="baseline-v1", group="baseline")
trackio.init(project="my-project", name="augmented-v1", group="augmented")

# Group by hyperparameter
trackio.init(project="hyperparam-sweep", name="lr-0.001", group="lr_0.001")
trackio.init(project="hyperparam-sweep", name="lr-0.01", group="lr_0.01")
```

## Configuration Best Practices

Keep config minimal — only log what's useful for comparing runs:

```python
trackio.init(
    project="qwen-sft-capybara",
    name="baseline-lr2e5",
    config={
        "model": "Qwen/Qwen2.5-0.5B",
        "dataset": "trl-lib/Capybara",
        "learning_rate": 2e-5,
        "num_epochs": 3,
        "batch_size": 8,
    }
)
```

## Embedding Dashboards

Embedding needs a Space that outsiders can open, which means publishing the metrics: do it only on
the human's explicit instruction. Embed Space dashboards in websites with query parameters:

```html
<iframe 
  src="https://username-trackio.hf.space/?project=my-project&metrics=train_loss,val_loss&sidebar=hidden" 
  style="width:1600px; height:500px; border:0;">
</iframe>
```

Query parameters:
- `project`: Filter to specific project
- `metrics`: Comma-separated metric names to show
- `sidebar`: `hidden` or `collapsed`
- `smoothing`: 0-20 (smoothing slider value)
- `xmin`, `xmax`: X-axis limits
