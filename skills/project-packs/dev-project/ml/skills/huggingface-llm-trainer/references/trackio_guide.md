# Trackio Integration for TRL Training

**Trackio** is an experiment tracking library that provides real-time metrics visualization for remote training on Hugging Face Jobs infrastructure.

**Defaults here:** Trackio logs to a local database (view it with `trackio show`); a Hugging Face Space is opt-in and private. With a trainer (`report_to="trackio"`) this is the default from transformers 5.6: 4.57–5.5 defaulted `trackio_space_id` to a public `trackio` Space, so require `transformers>=5.6.0`.

⚠️ **IMPORTANT**: For Jobs training (remote cloud GPUs):
- Training happens on ephemeral cloud runners (not your local machine)
- Local Trackio logs are deleted with the runner; to keep live metrics, opt in to a Space
- A Space dashboard keeps your training metrics after the job ends
- Spaces are **public by default**: whenever one is used, make it private (`hub_private_repo=True` in the trainer config, or `private=True` in `trackio.init()`)

## Setting Up Trackio for Jobs

**Step 1: Add trackio dependency**
```python
# /// script
# dependencies = [
#     "trl>=1.0.0",
#     "transformers>=5.6.0",  # Trackio is local by default from 5.6
#     "trackio",  # Required!
# ]
# ///
```

**Step 2 (optional): opt in to a private Space**

Only when the human wants a hosted dashboard. Trackio creates the Space if it does not exist; Spaces are public by default, so always make it private (Step 3). To create it yourself first:
- Hub UI at https://huggingface.co/new-space: Gradio SDK, visibility Private
- OR use command: `hf repos create my-trackio-dashboard --type space --space-sdk gradio --private`

**Step 3: Configure TRL to use Trackio**

The Trainer's Trackio callback calls `trackio.init()` when training starts and `trackio.finish()` when it ends, from these config fields. Do not call `trackio.init()` yourself as well: that opens a second run.
```python
SFTConfig(
    report_to="trackio",               # local by default from transformers 5.6
    project="my-training",             # Trackio project (default "huggingface")
    run_name="baseline-run",
    trackio_static_space_id=False,     # never sync a public static snapshot on a Hub push
    # Opt-in private Space only:
    # trackio_space_id="username/trackio",
    # hub_private_repo=True,           # makes the Space (and any Hub push) private
    # ... other config
)
```

**Step 4: Finish tracking**

Nothing to do with a trainer: the callback finishes the run when training ends, and a later `trackio.finish()` raises `RuntimeError` (no current run). In a custom loop without a trainer, call `trackio.finish()` once at the end.

## What Trackio Tracks

Trackio automatically logs:
- ✅ Training loss
- ✅ Learning rate
- ✅ GPU utilization and memory (when an NVIDIA GPU is detected and `nvidia-ml-py` is installed — true for standard Jobs GPU flavors)
- ✅ Training throughput
- ✅ Custom metrics

## How It Works with Jobs (opt-in Space)

1. **Training runs** → Metrics stream to the running Space in small batches (sub-second)
2. **Space unreachable or still building** → Metrics spill to an HF Bucket (auto-derived from `space_id`, or pinned with `bucket_id=`) every ~30 seconds
3. **Space dashboard** → Stores its SQLite DB in the Bucket and ingests spilled metrics every ~15 seconds
4. **Job completes** → finishing the run (done by the Trainer callback, or by your `trackio.finish()` in a custom loop) drains any pending metrics so everything is persisted

## Default Configuration Pattern

**Use sensible defaults for trackio configuration unless user requests otherwise.**

### Recommended Defaults

```python
SFTConfig(
    report_to="trackio",              # local by default from transformers 5.6
    project="qwen-capybara-sft",
    run_name="baseline-run",          # Descriptive name user will recognize
    trackio_static_space_id=False,    # never sync a public static snapshot on a Hub push
    # no trackio_space_id: logs stay local
)
```

**Key principles:**
- **Space**: none by default (local logs). When the human opts in: `{username}/trackio`, private (`trackio_space_id="{username}/trackio"`, `hub_private_repo=True`, `trackio_static_space_id=False`)
- **Run naming**: Unless otherwise specified, name the run in a way the user will recognize
- **Config**: the callback already logs the training arguments and model config; add nothing else unless requested
- **Grouping**: Optional - only use if user requests organizing related experiments (a `trackio.init()` argument; the Trainer callback sets no group)

## Grouping Runs (Optional)

The `group` parameter helps organize related runs together in the dashboard sidebar. This is useful when user is running multiple experiments with different configurations but wants to compare them together:

```python
# Example: Group runs by experiment type
trackio.init(project="my-project", name="baseline-run-1", group="baseline")
trackio.init(project="my-project", name="augmented-run-1", group="augmented")
trackio.init(project="my-project", name="tuned-run-1", group="tuned")
```

Runs with the same group name can be grouped together in the sidebar, making it easier to compare related experiments. You can group by any configuration parameter:

```python
# Hyperparameter sweep - group by learning rate
trackio.init(project="hyperparam-sweep", name="lr-0.001-run", group="lr_0.001")
trackio.init(project="hyperparam-sweep", name="lr-0.01-run", group="lr_0.01")
```

## Environment Variables for Jobs

You can configure trackio using environment variables instead of passing parameters to `trackio.init()`. This is useful for managing configuration across multiple jobs.



**`TRACKIO_SPACE_ID`** (opt-in)
Logs to that Space when no `space_id` (or `trackio_space_id`) is passed. Spaces are public by default, so whenever you set it keep `hub_private_repo=True` (trainer) or `private=True` (`trackio.init()`).

**`HF_TOKEN`**
Required for creating Spaces and writing metrics to the HF Bucket (passed via `secrets`):
```python
hf_jobs("uv", {
    "script": "...",
    "secrets": {
        "HF_TOKEN": "$HF_TOKEN"  # Enables Space creation and Hub push
    }
})
```

### Example with Environment Variables

Launch on HF Jobs only if the project chose cloud runs and committed a budget; if the project keeps run records, record the run before launching it.

```python
hf_jobs("uv", {
    "script": """
# Custom training loop - with a TRL trainer, use the config fields above instead
import trackio
from datetime import datetime

# Auto-generate run name
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
run_name = f"sft_qwen25_{timestamp}"

# `project` is required; space_id comes from TRACKIO_SPACE_ID only if it is set (opt-in)
trackio.init(project="sft-experiments", name=run_name, group="SFT", private=True)

# ... training code ...
trackio.finish()
""",
    "flavor": "a10g-large",
    "timeout": "2h",
    "secrets": {"HF_TOKEN": "$HF_TOKEN"}
})
```

**When to use environment variables:**
- Managing multiple jobs with same configuration
- Keeping training scripts portable across projects
- Separating configuration from code

**When to use direct parameters:**
- Single job with specific configuration
- When clarity in code is preferred
- When each job has different project/space

## Viewing the Dashboard

After starting training:
1. Locally: run `trackio show`. With an opt-in private Space: `https://huggingface.co/spaces/username/trackio` (visible to you when logged in)
2. The Gradio dashboard shows all tracked experiments
3. Filter by project, compare runs, view charts with smoothing

## Recommendation

- **Trackio**: Best for real-time monitoring during long training runs
- **Weights & Biases**: Best for team collaboration, requires account
