---
name: modal
description: >-
  Runs Python on Modal's serverless cloud containers and GPUs (billed per second): Apps and
  Functions, container Images, GPU selection, Volumes, Secrets, web endpoints, schedules, scaling,
  Sandboxes. Use when a project has chosen Modal for training, fine-tuning, batch inference or
  serving: "用 Modal 跑", "租云 GPU 跑训练", "部署到 Modal". Distinct from skypilot, which launches
  task YAML on any cloud or Kubernetes rather than Python functions on Modal.
license: MIT
compatibility: "paid — needs a Modal account (a profile in ~/.modal.toml or MODAL_TOKEN_ID / MODAL_TOKEN_SECRET) and a payment method for GPUs; modal 1.7.0 on Python 3.11-3.15; network access"
allowed-tools: Read Write Edit Bash
metadata:
  library-license: Apache-2.0
  source: >-
    Vendored from K-Dense-AI/scientific-agent-skills `skills/modal` (MIT) at a92663a, without its
    upstream self-citation section; the frontmatter licence corrected (Apache-2.0 is
    the SDK's), a Cost section added, and credentials read only from a Modal profile or the two
    MODAL_TOKEN_* variables, never from .env files.
  version: "1.5"
  last-reviewed: "2026-12-01"
  scanner-note: >-
    2026-12-01. skill-scanner: 0 findings. skillspector (--no-llm): DO_NOT_INSTALL, 100, all 14
    issues reviewed and none real: PE3 on the Secrets reference (Modal's own API for passing keys,
    with warnings against uploading a whole .env), AE1 static-parse coverage, TM3 on the text that
    warns web endpoints are public, and image-build, schedule and webhook examples. The skill bills
    a cloud account by nature; it is mounted per topic only when the selection commits dollars.
  tested-sdk: "modal 1.6.0 (upstream review); text checked against the 1.7.0 source on 2026-12-01"
  skill-author: K-Dense Inc.
  openclaw:
    envVars:
    - name: MODAL_TOKEN_ID
      required: false
      description: Modal token id.
    - name: MODAL_TOKEN_SECRET
      required: false
      description: Modal token secret.
---

# Modal

## Overview

Modal is a cloud platform for running Python code serverlessly, with a focus on AI/ML workloads. Key capabilities:
- **GPU compute** on demand (including H100, H200, B200 and B300)
- **Serverless functions** with autoscaling from zero to thousands of containers
- **Custom container images** built entirely in Python code
- **Persistent storage** via Volumes for model weights and datasets
- **Web endpoints** for serving models and APIs
- **Scheduled jobs** via cron or fixed intervals
- **Container reuse** and warm pools to reduce cold starts (model loading still takes time)

Modal Apps and Images are defined in Python; existing Dockerfiles are also supported.

## When to Use This Skill

Use this skill when:
- Deploy or serve AI/ML models in the cloud
- Run GPU-accelerated computations (training, inference, fine-tuning)
- Create serverless web APIs or endpoints
- Scale batch processing jobs in parallel
- Schedule recurring tasks (data pipelines, retraining, scraping)
- Need persistent cloud storage for model weights or datasets
- Want to run code in custom container environments
- Build job queues or async task processing systems

## Installation and Authentication

### Install

```bash
uv pip install "modal==1.7.0"
```

Reviewed against SDK 1.6.0 and current [release notes](https://modal.com/docs/sdk/py/releases).
Local SDK construction and selected handlers were tested; remote builds, deployments,
GPU inference and cloud limits were not executed. Snippets using model/data placeholders
or third-party workloads are illustrative and require their stated dependencies.
Re-checked against the modal 1.7.0 source and release notes on 2026-12-01 (nothing executed).
SDK 1.7.0 needs Python 3.11 or later, and Function Images on Python 3.10 are no longer supported.

### Authenticate

Prefer existing credentials before creating new ones. Only the two Modal-specific
variables below are relevant — do not read, load, or expose any other environment
variables, and do not open `.env` files:

1. Reuse an existing Modal profile, or check whether both `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` are set; report presence only, never the values.
2. If neither exists, stop and ask the human to authenticate (for example by running interactive `modal setup` themselves). The SDK supports profiles in `.modal.toml`; environment tokens are optional when a profile authenticates.

```bash
modal setup
```

This opens a browser for authentication. For CI/CD or headless environments, use environment variables:

```bash
export MODAL_TOKEN_ID=<your-token-id>
export MODAL_TOKEN_SECRET=<your-token-secret>
```

In CI, set both from the CI secret store. In an interactive shell prefer `modal token set` with no
arguments: it prompts for both values without echoing them, so the secret stays out of shell history.

If neither an existing profile nor a token pair is available, create credentials at https://modal.com/settings

Check [current pricing](https://modal.com/pricing) and workspace quotas before sizing a run. GPU use requires a payment method even when credits remain.

**Reference**: See `references/getting-started.md` for detailed setup and first app walkthrough.

## Cost

Modal bills CPU, memory and GPU time per second while containers run, and GPU use needs a payment
method even when credits remain. So:

- Use Modal only when the project has chosen it and committed a budget (GPU-hours or money). Check
  [current pricing](https://modal.com/pricing) and estimate the run's cost before launching.
- If the project keeps run records, record the run before `modal run` or `modal deploy`.
- Bound every Function: set `timeout=` and `max_containers=`, and leave `min_containers` at 0 unless
  warm capacity is needed and budgeted, because warm containers bill while idle.
- Stop what you start: `modal app stop <name>` ends deployed apps and their schedules; check
  `modal app list` afterwards.
- A deployed web endpoint gets a URL anyone can call; protect it (for example
  `requires_proxy_auth=True`) unless the human wants it public.

## Core Concepts

### App and Functions

A Modal `App` groups related functions. Functions decorated with `@app.function()` run remotely in the cloud:

```python
import modal

app = modal.App("my-app")

@app.function()
def square(x):
    return x ** 2

@app.local_entrypoint()
def main():
    # .remote() runs in the cloud
    print(square.remote(42))
```

Run with `modal run script.py`. Deploy with `modal deploy script.py`.

**Reference**: See `references/functions.md` for lifecycle hooks, classes, `.map()`, `.spawn()`, and more.

### Container Images

Modal builds container images from Python code. The recommended package installer is `uv`:

```python
image = (
    modal.Image.debian_slim(python_version="3.11")
    .uv_pip_install("torch==2.12.0", "transformers==5.9.0", "accelerate==1.13.0")
    .apt_install("git")
)

@app.function(image=image, gpu="L40S")
def inference(prompt):
    from transformers import pipeline
    pipe = pipeline("text-generation", model="openai-community/gpt2", device=0)
    return pipe(prompt)
```

Key image methods:
- `.uv_pip_install()` — Install Python packages with uv (recommended)
- `.pip_install()` — Install with pip (fallback)
- `.apt_install()` — Install system packages
- `.run_commands()` — Run shell commands during build
- `.run_function()` — Run Python during build (e.g., download model weights)
- `.add_local_python_source()` — Add local modules
- `.env()` — Set environment variables

**Reference**: See `references/images.md` for Dockerfiles, micromamba, caching, GPU build steps.

### GPU Compute

Request GPUs via the `gpu` parameter:

```python
@app.function(gpu="H100")
def train_model():
    import torch
    device = torch.device("cuda")
    # GPU training code here

# Multiple GPUs
@app.function(gpu="H100:4")
def distributed_training():
    ...

# GPU fallback chain
@app.function(gpu=["H100", "A100-80GB", "A100-40GB"])
def flexible_inference():
    ...
```

Available GPU strings include T4, L4, A10, L40S, A100, A100-40GB, A100-80GB, RTX-PRO-6000, H100, H200, B200, B200+ and B300.

- GPUs are always specified as **strings** (e.g. `gpu="H100"`, `gpu="H100:4"`). The old `modal.gpu.*` objects are gone: SDK 1.6 and 1.7 have no `modal.gpu` module.
- Up to 8 GPUs per container (except A10: up to 4)
- L40S is recommended for inference (cost/performance balance, 48 GB VRAM)
- H100/A100 can be auto-upgraded to H200/A100-80GB at no extra cost; explicit A100-40GB selects 40 GB
- Use `gpu="H100!"` to prevent auto-upgrade
- B300 and B200+ require CUDA 13.1+ compatibility; RTX-PRO-6000 has 96 GB VRAM

**Reference**: See `references/gpu.md` for GPU selection guidance and multi-GPU training.

### Volumes (Persistent Storage)

Volumes provide distributed, persistent file storage:

```python
vol = modal.Volume.from_name("model-weights", create_if_missing=True)

@app.function(volumes={"/data": vol})
def save_model():
    import torch
    model = train_model()  # Application-defined training code
    # Write to the mounted path
    with open("/data/model.pt", "wb") as f:
        torch.save(model.state_dict(), f)
    vol.commit()

@app.function(volumes={"/data": vol})
def load_model():
    import torch
    vol.reload()
    model = MyModel()  # Application-defined architecture
    model.load_state_dict(torch.load("/data/model.pt", weights_only=True))
```

- Optimized for write-once, read-many workloads (model weights, datasets)
- CLI access: `modal volume ls`, `modal volume put`, `modal volume get`
- Background auto-commits every few seconds
- For a producer/consumer handoff, close output files and explicitly `vol.commit()`
  before signaling completion; an already mounted consumer must close its open
  volume handles and `vol.reload()` before reading the new state. A successful
  function return or background commit timer is not a freshness check. Give
  concurrent runs distinct output paths. See the [commit/reload contract](https://modal.com/docs/guide/volumes).
- Mount read-only or limit to a subdirectory with `vol.with_mount_options(read_only=True, sub_path="subset")`

**Reference**: See `references/volumes.md` for v2 volumes, concurrent writes, and best practices.

### Secrets

Securely pass credentials to functions:

```python
@app.function(secrets=[modal.Secret.from_name("my-api-keys")])
def call_api():
    import os
    api_key = os.environ["API_KEY"]
    # Use the key
```

Create secrets in the dashboard, or via CLI without putting the value on the command line:
`modal secret create my-api-keys 'API_KEY=-'` (a `-` value opens an editor for it).

Prefer named Secrets (`modal.Secret.from_name(...)`). `modal.Secret.from_dotenv()` uploads **every**
entry of the first `.env` file it finds, searching upward from the working directory, so it can ship
unrelated credentials; use it only with a file that holds exactly the intended keys.

**Reference**: See `references/secrets.md` for dashboard setup, multiple secrets, and templates.

### Web Endpoints

Serve models and APIs as web endpoints:

```python
web_image = modal.Image.debian_slim().uv_pip_install("fastapi[standard]==0.136.3")

@app.function(image=web_image)
@modal.fastapi_endpoint(requires_proxy_auth=True)
def predict(text: str):
    return {"result": model.predict(text)}
```

Web endpoints are public by default (`requires_proxy_auth=False` in every web decorator): anyone
with the URL can call them and run up the bill. Keep `requires_proxy_auth=True`, and make an endpoint
public only on the human's explicit instruction. Callers then send a Proxy Token (created in the
dashboard or with `modal workspace proxy-tokens`) as `Modal-Key` / `Modal-Secret` headers.

- `modal serve script.py` — Development with hot reload and a temporary URL on the public internet
- `modal deploy script.py` — Production deployment with permanent URL
- Supports FastAPI, ASGI (Starlette, FastHTML), WSGI (Flask, Django), WebSockets
- Request bodies up to 4 GiB, unlimited response size

**Reference**: See `references/web-endpoints.md` for ASGI/WSGI apps, streaming, auth, and WebSockets.

### Scheduled Jobs

Run functions on a schedule:

```python
@app.function(schedule=modal.Cron("0 9 * * *"))  # Daily at 9 AM UTC
def daily_pipeline():
    # ETL, retraining, scraping, etc.
    ...

@app.function(schedule=modal.Period(hours=6))
def periodic_check():
    ...
```

Deploy with `modal deploy script.py` to activate the schedule.
Cost: a deployed schedule keeps running (and billing) until you remove it or `modal app stop` the app.

- `modal.Cron("...")` — Standard cron syntax, stable across deploys
- `modal.Period(hours=N)` — Fixed interval, resets on redeploy
- Monitor runs in the Modal dashboard

**Reference**: See `references/scheduled-jobs.md` for cron syntax and management.

### Scaling and Concurrency

Modal autoscales containers automatically. Configure limits:

```python
@app.function(
    max_containers=100,    # Upper limit
    min_containers=2,      # Keep warm for low latency
    buffer_containers=5,   # Reserve capacity
    scaledown_window=300,  # Idle seconds before shutdown
)
def process(data):
    ...
```

Cost: once deployed, `min_containers` and `buffer_containers` keep containers running, and billed,
even when idle; use them only when warm capacity is budgeted.

Process inputs in parallel with `.map()`:

```python
results = list(process.map([item1, item2, item3, ...]))
```

Enable concurrent request handling per container with `@modal.concurrent`. Set
`target_inputs` (the autoscaler's per-container target) below `max_inputs` (the hard
cap) to keep headroom while scaling up:

```python
@app.function()
@modal.concurrent(max_inputs=10, target_inputs=8)
async def handle_request(req):
    ...
```

Reconfigure a deployed Function or Cls at invocation time without redeploying using
`Function.with_options()` / `Function.with_concurrency()` / `Function.with_batching()`
(and `Cls.with_options()`):

```python
Model = modal.Cls.from_name("my-app", "Model")
fast = Model.with_options(gpu="H200", max_containers=20)
fast().generate.remote(prompt)
```

**Reference**: See `references/scaling.md` for `.map()`, `.starmap()`, `.spawn()`, and limits.

### Resource Configuration

```python
@app.function(
    cpu=4.0,              # Physical cores (not vCPUs)
    memory=16384,         # MiB
    ephemeral_disk=51200, # MiB (up to 3 TiB)
    timeout=3600,         # Seconds
)
def heavy_computation():
    ...
```

Defaults: 0.125 CPU cores, 128 MiB memory. Billed on max(request, usage).
Use `cpu=(request, limit)` and `memory=(request, limit)` for explicit limits.

**Reference**: See `references/resources.md` for limits and billing details.

## Classes with Lifecycle Hooks

For stateful workloads (e.g., loading a model once and serving many requests):

```python
@app.cls(gpu="L40S", image=image)
class Predictor:
    @modal.enter()
    def load_model(self):
        self.model = load_heavy_model()  # Runs once on container start

    @modal.method()
    def predict(self, text: str):
        return self.model(text)

    @modal.exit()
    def cleanup(self):
        ...  # Runs on container shutdown
```

Call with: `Predictor().predict.remote("hello")`

## Sandboxes

For running untrusted or dynamically generated code (for example, AI-agent output or a code interpreter), use a `modal.Sandbox` — an isolated container you create and control programmatically rather than a decorated Function:

```python
app = modal.App.lookup("sandbox-demo", create_if_missing=True)

# Isolated container; restrict egress for untrusted workloads
sb = modal.Sandbox.create(
    app=app,
    image=modal.Image.debian_slim(),
    block_network=True,
    timeout=60,
)

try:
    sb.filesystem.write_text("print(2 ** 10)\n", "/tmp/job.py")
    proc = sb.exec("python", "/tmp/job.py")
    output = proc.stdout.read()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("Sandbox command failed")
    print(output)
finally:
    sb.terminate(wait=True)
```

- Run commands inside the sandbox with its `exec` method (e.g. run `python /tmp/job.py`) and read stdout from the returned process handle — see `references/api_reference.md`
- Restrict egress with `block_network=True`, or (SDK 1.7) with
  `outbound_policy=modal.OutboundPolicy(routes=[modal.OutboundRoute.ip(cidrs=[...]), modal.OutboundRoute.any().block()])`;
  `outbound_cidr_allowlist=` is deprecated and cannot be combined with `outbound_policy`.
  Restrict inbound tunnels with `inbound_cidr_allowlist=[...]`
- Since SDK 1.6, `Sandbox.create()` blocks until scheduled; creation can raise `ResourceExhaustedError`
- `sb.snapshot_filesystem()` returns an Image with a default 30-day TTL, not permanent storage
- Ideal for code interpreters, agent tool execution, and per-user isolation

## Common Workflow Patterns

### GPU Model Inference Service

```python
import modal

app = modal.App("llm-service")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .uv_pip_install("vllm==0.21.0", "fastapi[standard]==0.136.3")
)

@app.cls(gpu="H100", image=image, max_containers=1)
class LLMService:
    @modal.enter()
    def load(self):
        from vllm import LLM
        self.llm = LLM(model="Qwen/Qwen3-8B", max_model_len=4096)

    @modal.fastapi_endpoint(method="POST", requires_proxy_auth=True)
    def generate(self, body: dict):
        from vllm import SamplingParams
        params = SamplingParams(max_tokens=256)
        outputs = self.llm.generate([body["prompt"]], sampling_params=params)
        return {"text": outputs[0].outputs[0].text}
```

### Batch Processing Pipeline

Use `.map()` over independent inputs, unique output paths per run/chunk, and an
explicit Volume commit before returning. See the complete illustrative batch
pattern in `references/examples.md`.

### Scheduled Data Pipeline

```python
app = modal.App("etl-pipeline")

@app.function(
    schedule=modal.Cron("0 */6 * * *"),  # Every 6 hours; bills each run until the app is stopped
    secrets=[modal.Secret.from_name("db-credentials")],
)
def etl_job():
    import os
    db_url = os.environ["DATABASE_URL"]
    # Extract, transform, load
    ...
```

## CLI Reference

| Command | Description |
|---------|-------------|
| `modal setup` | Authenticate with Modal |
| `modal run script.py` | Run a script's local entrypoint |
| `modal serve script.py` | Dev server with hot reload |
| `modal deploy script.py` | Deploy to production |
| `modal volume ls <name>` | List files in a volume |
| `modal volume put <name> <file>` | Upload file to volume |
| `modal volume get <name> <file>` | Download file from volume |
| `modal secret create <name> 'K=-'` | Create a secret (`-` opens an editor; keeps the value out of shell history) |
| `modal secret list` | List secrets |
| `modal app list` | List deployed apps |
| `modal app stop <name>` | Stop a deployed app |

## Security Notes

- **Credentials:** Reuse an existing profile or the two `MODAL_TOKEN_*` values for SDK authentication. Read only workload-specific keys when explicitly needed for that workload; never dump environments or forward platform tokens to containers.
- **Subprocess / custom servers:** Some patterns here (multi-GPU training launchers, `@modal.web_server` apps) call `subprocess.run`/`subprocess.Popen` or shell commands during builds. Keep argument lists fixed and hardcoded. Never construct subprocess or shell arguments from unsanitized user input — pass untrusted values as data (files, env vars, stdin), not as command arguments.
- **Untrusted code:** Run user- or model-generated code inside a `modal.Sandbox` (see above), not a regular Function, and restrict network access with `block_network=True` or an `outbound_policy`.

## Reference Files

Detailed documentation for each topic:

- `references/getting-started.md` — Installation, authentication, first app
- `references/functions.md` — Functions, classes, lifecycle hooks, remote execution
- `references/images.md` — Container images, package installation, caching
- `references/gpu.md` — GPU types, selection, multi-GPU, training
- `references/volumes.md` — Persistent storage, file management, v2 volumes
- `references/secrets.md` — Credentials, environment variables, dotenv
- `references/web-endpoints.md` — FastAPI, ASGI/WSGI, streaming, auth, WebSockets
- `references/scheduled-jobs.md` — Cron, periodic schedules, management
- `references/scaling.md` — Autoscaling, concurrency, .map(), limits
- `references/resources.md` — CPU, memory, disk, timeout configuration
- `references/examples.md` — Common use cases and patterns
- `references/api_reference.md` — Key API classes and methods

Read these files when detailed information is needed beyond this overview.
