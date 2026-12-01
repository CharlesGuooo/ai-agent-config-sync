---
name: skypilot
description: >-
  Launches training, evaluation and batch jobs on cloud GPUs or Kubernetes with SkyPilot:
  task YAML, spot instances with recovery, managed jobs, autostop, multi-node runs, cost checks.
  Use when the project has chosen rented cloud compute and committed a budget: "租云 GPU 跑实验",
  "SkyPilot 起集群". Distinct from modal, which runs Python functions on Modal's own serverless GPUs.
license: MIT
compatibility: "paid — needs credentials for at least one cloud or a Kubernetes cluster (sky check); every launch bills that account; skypilot 0.14.3"
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  skill-author: Orchestra Research
  last-reviewed: "2026-12-01"
  source: >-
    Adapted from Orchestra-Research/AI-Research-SKILLs `09-infrastructure/skypilot` (MIT) at c4c0e5b.
---

# SkyPilot Multi-Cloud Orchestration

Comprehensive guide to running ML workloads across clouds with automatic cost optimization using SkyPilot.

## When to use SkyPilot

**Use SkyPilot when:**
- Running ML workloads across multiple clouds (AWS, GCP, Azure, etc.)
- Need cost optimization with automatic cloud/region selection
- Running long jobs on spot instances with auto-recovery
- Managing distributed multi-node training
- Want unified interface for 20+ cloud providers
- Need to avoid vendor lock-in

**Key features:**
- **Multi-cloud**: AWS, GCP, Azure, Kubernetes, Lambda, RunPod, 20+ providers
- **Cost optimization**: Automatic cheapest cloud/region selection
- **Spot instances**: 3-6x cost savings with automatic recovery (unverified as of 2026-12-01)
- **Distributed training**: Multi-node jobs with gang scheduling
- **Managed jobs**: Auto-recovery, checkpointing, fault tolerance
- **Sky Serve**: Model serving with autoscaling

**Use alternatives instead:**
- **Modal**: For simpler serverless GPU with Python-native API
- **RunPod**: For single-cloud persistent pods
- **Kubernetes**: For existing K8s infrastructure
- **Ray**: For pure Ray-based orchestration

## Cost

SkyPilot rents cloud machines: every cluster, managed job and service bills the account that
`sky check` enables, until it is torn down.

- Launch only when the project has chosen cloud compute and committed a budget for it.
- Check prices first: `sky show-gpus A100` lists hourly prices per cloud, and
  `sky launch --dryrun task.yaml` prints the optimizer's estimated cost per hour without provisioning.
- If the project keeps run records, record the run before `sky launch` or `sky jobs launch`.
- Always set autostop with teardown: `-i 30 --down` on `sky launch`, `sky autostop CLUSTER -i 30 --down`
  on a running cluster, or `resources.autostop: {idle_minutes: 30, down: true}` in the task YAML.
- Consider `resources.max_hourly_cost` (USD per instance-hour; checked against spot prices when
  `use_spot: true`) to keep the optimizer off expensive instances.
- Tear down when done with `sky down CLUSTER`, and confirm with `sky status` that nothing is left running.
- Secrets come only from your local environment at launch time: `--secret NAME` copies `$NAME`.
  Never write a secret value into a task YAML.

## Quick start

### Installation

```bash
pip install "skypilot[aws,gcp,azure,kubernetes]"

# Verify cloud credentials
sky check
```

### Hello World

Create `hello.yaml`:
```yaml
resources:
  accelerators: T4:1

run: |
  nvidia-smi
  echo "Hello from SkyPilot!"
```

Launch (this bills until the cluster is down; `-i 10 --down` tears it down after 10 idle minutes):
```bash
sky launch -c hello -i 10 --down hello.yaml

# SSH to cluster
ssh hello

# Terminate
sky down hello
```

## Core concepts

### Task YAML structure

```yaml
# Task name (optional)
name: my-task

# Resource requirements
resources:
  infra: aws/us-west-2    # Optional: auto-select if omitted (cloud:/region:/zone: are deprecated)
  accelerators: A100:4    # GPU type and count
  cpus: 8+                # Minimum CPUs
  memory: 32+             # Minimum memory (GB)
  use_spot: true          # Use spot instances
  disk_size: 256          # Disk size (GB)
  autostop:               # Tear the cluster down after 30 idle minutes
    idle_minutes: 30
    down: true

# Number of nodes for distributed training
num_nodes: 2

# Working directory (synced to ~/sky_workdir)
workdir: .

# Setup commands (run once)
setup: |
  pip install -r requirements.txt

# Run commands
run: |
  python train.py
```

### Key commands

| Command | Purpose |
|---------|---------|
| `sky launch` | Launch cluster and run task |
| `sky exec` | Run task on existing cluster |
| `sky status` | Show cluster status |
| `sky stop` | Stop cluster (preserve state) |
| `sky down` | Terminate cluster |
| `sky logs` | View task logs |
| `sky queue` | Show job queue |
| `sky jobs launch` | Launch managed job |
| `sky serve up` | Deploy serving endpoint |

## GPU configuration

### Available accelerators

```yaml
# NVIDIA GPUs
accelerators: T4:1
accelerators: L4:1
accelerators: A10G:1
accelerators: L40S:1
accelerators: A100:4
accelerators: A100-80GB:8
accelerators: H100:8

# Cloud-specific
accelerators: V100:4         # AWS/GCP
accelerators: TPU-v4-8       # GCP TPUs
```

### GPU fallbacks

```yaml
resources:
  accelerators:
    H100: 8
    A100-80GB: 8
    A100: 8
  any_of:
    - infra: gcp
    - infra: aws
    - infra: azure
```

### Spot instances

```yaml
resources:
  accelerators: A100:8
  use_spot: true
  job_recovery:            # Recovery strategy for managed jobs; spot_recovery: is no longer accepted
    strategy: FAILOVER     # or EAGER_NEXT_REGION (the default)
```

## Cluster management

### Launch and execute

```bash
# Launch new cluster (tears itself down after 30 idle minutes)
sky launch -c mycluster -i 30 --down task.yaml

# Run on existing cluster (skip setup)
sky exec mycluster another_task.yaml

# Interactive SSH
ssh mycluster

# Stream logs
sky logs mycluster
```

### Autostop

```yaml
resources:
  accelerators: A100:4
  autostop:
    idle_minutes: 30
    down: true  # Terminate instead of stop
```

```bash
# Set autostop via CLI
sky autostop mycluster -i 30 --down
```

### Cluster status

```bash
# All clusters
sky status

# Detailed view (-u lists every user's clusters)
sky status -v
```

## Distributed training

### Multi-node setup

```yaml
resources:
  accelerators: A100:8

num_nodes: 4  # 4 nodes × 8 GPUs = 32 GPUs total

setup: |
  pip install torch torchvision

run: |
  torchrun \
    --nnodes=$SKYPILOT_NUM_NODES \
    --nproc_per_node=$SKYPILOT_NUM_GPUS_PER_NODE \
    --node_rank=$SKYPILOT_NODE_RANK \
    --master_addr=$(echo "$SKYPILOT_NODE_IPS" | head -n1) \
    --master_port=12355 \
    train.py
```

### Environment variables

| Variable | Description |
|----------|-------------|
| `SKYPILOT_NODE_RANK` | Node index (0 to num_nodes-1) |
| `SKYPILOT_NODE_IPS` | Newline-separated IP addresses |
| `SKYPILOT_NUM_NODES` | Total number of nodes |
| `SKYPILOT_NUM_GPUS_PER_NODE` | GPUs per node |

### Head-node-only execution

```bash
run: |
  if [ "${SKYPILOT_NODE_RANK}" == "0" ]; then
    python orchestrate.py
  fi
```

## Managed jobs

### Spot recovery

```bash
# Launch managed job with spot recovery
sky jobs launch -n my-job train.yaml
```

### Checkpointing

```yaml
name: training-job

file_mounts:
  /checkpoints:
    name: my-checkpoints
    store: s3
    mode: MOUNT

resources:
  accelerators: A100:8
  use_spot: true

run: |
  python train.py \
    --checkpoint-dir /checkpoints \
    --resume-from-latest
```

### Job management

```bash
# List jobs
sky jobs queue

# View logs (a bare argument is a job ID; use -n for the job name)
sky jobs logs -n my-job

# Cancel job
sky jobs cancel -n my-job
```

## File mounts and storage

### Local file sync

```yaml
workdir: ./my-project  # Synced to ~/sky_workdir

file_mounts:
  /data/config.yaml: ./config.yaml
  ~/.vimrc: ~/.vimrc
```

### Cloud storage

```yaml
file_mounts:
  # Mount S3 bucket
  /datasets:
    source: s3://my-bucket/datasets
    mode: MOUNT  # Stream from S3

  # Copy GCS bucket
  /models:
    source: gs://my-bucket/models
    mode: COPY  # Pre-fetch to disk

  # Cached mount (fast writes)
  /outputs:
    name: my-outputs
    store: s3
    mode: MOUNT_CACHED
```

### Storage modes

| Mode | Description | Best For |
|------|-------------|----------|
| `MOUNT` | Stream from cloud | Large datasets, read-heavy |
| `COPY` | Pre-fetch to disk | Small files, random access |
| `MOUNT_CACHED` | Cache with async upload | Checkpoints, outputs |

## Sky Serve (Model Serving)

### Basic service

A service publishes an endpoint on the internet and keeps at least `min_replicas` GPU replicas
running (billed) until `sky serve down`: deploy one only when the human asks, and protect it.

```yaml
# service.yaml
service:
  readiness_probe: /health       # vLLM leaves /health open even when an API key is set
  replica_policy:
    min_replicas: 1
    max_replicas: 10
    target_qps_per_replica: 2.0

resources:
  accelerators: A100:1
  ports: 8000                    # required: the replica port the load balancer forwards to

secrets:                         # names only; values come from --secret at deploy time
  HF_TOKEN: null
  VLLM_API_KEY: null             # vLLM then requires "Authorization: Bearer <key>" on /v1/*

setup: |
  uv venv --python 3.12 --seed
  source .venv/bin/activate
  uv pip install vllm==0.34.0 --torch-backend=auto

run: |
  source .venv/bin/activate
  vllm serve meta-llama/Llama-2-7b-chat-hf --host 0.0.0.0 --port 8000
```

```bash
# Deploy (the token values are read from your local environment)
sky serve up -n my-service service.yaml --secret HF_TOKEN --secret VLLM_API_KEY

# Check status
sky serve status

# Get endpoint
sky serve status my-service
```

### Autoscaling policies

```yaml
service:
  replica_policy:
    min_replicas: 1
    max_replicas: 10
    target_qps_per_replica: 2.0
    upscale_delay_seconds: 60
    downscale_delay_seconds: 300
  load_balancing_policy: round_robin
```

## Cost optimization

### Automatic cloud selection

```yaml
# SkyPilot finds cheapest option
resources:
  accelerators: A100:8
  # No cloud specified - auto-select cheapest
```

```bash
# Show optimizer decision
sky launch task.yaml --dryrun
```

### Cloud preferences

```yaml
resources:
  accelerators: A100:8
  any_of:
    - infra: gcp/us-central1
    - infra: aws/us-east-1
    - infra: azure
```

Cap the per-instance price as well: `max_hourly_cost: 30` under `resources` (USD per hour).

### Environment variables

```yaml
# envs are plain settings: never read from your local environment, and not redacted
envs:
  WANDB_PROJECT: my-project

# secrets: names only; the values are supplied at launch
secrets:
  HF_TOKEN: null
  WANDB_API_KEY: null
```

Launch with `--secret HF_TOKEN --secret WANDB_API_KEY`: a bare `--secret NAME` copies `$NAME` from your
local environment, and secret values are redacted in logs and the dashboard. Never write a secret
value into the YAML. A list such as `- HF_TOKEN` under `secrets:` is rejected by SkyPilot 0.14.

## Common workflows

### Workflow 1: Fine-tuning with checkpoints

```yaml
name: llm-finetune

file_mounts:
  /checkpoints:
    name: finetune-checkpoints
    store: s3
    mode: MOUNT_CACHED

resources:
  accelerators: A100:8
  use_spot: true

setup: |
  pip install transformers accelerate

run: |
  python train.py \
    --checkpoint-dir /checkpoints \
    --resume
```

### Workflow 2: Hyperparameter sweep

```yaml
name: hp-sweep   # env vars are not substituted in name; set per-job names with -n

envs:
  RUN_ID: 0
  LEARNING_RATE: 1e-4
  BATCH_SIZE: 32

resources:
  accelerators: A100:1
  use_spot: true

run: |
  python train.py \
    --lr $LEARNING_RATE \
    --batch-size $BATCH_SIZE \
    --run-id $RUN_ID
```

```bash
# Launch multiple jobs. Ten A100 jobs bill in parallel: size the loop to the committed budget.
# -d returns after submission (otherwise each launch streams logs and the loop runs serially);
# -y skips the confirmation prompt.
for i in {1..10}; do
  sky jobs launch -d -y -n hp-sweep-$i sweep.yaml \
    --env RUN_ID=$i \
    --env LEARNING_RATE=$(python -c "import random; print(10**random.uniform(-5,-3))")
done
```

## Debugging

```bash
# SSH to cluster
ssh mycluster

# View logs
sky logs mycluster

# Check job queue
sky queue mycluster

# View managed job logs
sky jobs logs -n my-job
```

## Common issues

| Issue | Solution |
|-------|----------|
| Quota exceeded | Request quota increase, try different region |
| Spot preemption | Use `sky jobs launch` for auto-recovery |
| Slow file sync | Use `MOUNT_CACHED` mode for outputs |
| GPU not available | Use `any_of` for fallback clouds |

## References

- **[Advanced Usage](references/advanced-usage.md)** - Multi-cloud, optimization, production patterns
- **[Troubleshooting](references/troubleshooting.md)** - Common issues and solutions

## Resources

- **Documentation**: https://docs.skypilot.co
- **GitHub**: https://github.com/skypilot-org/skypilot
- **Slack**: https://slack.skypilot.co
- **Examples**: https://github.com/skypilot-org/skypilot/tree/master/examples

Sources: adapted from Orchestra-Research/AI-Research-SKILLs `09-infrastructure/skypilot` (MIT); commands checked against skypilot 0.14.3 source on 2026-12-01.
