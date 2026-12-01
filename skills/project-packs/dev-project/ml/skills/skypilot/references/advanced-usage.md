# SkyPilot Advanced Usage Guide

Every launch, managed job and service here bills a cloud account: launch only within a committed
budget, set autostop with `--down`, and tear down with `sky down` (see "Cost" in SKILL.md).

## Multi-Cloud Strategies

### Cloud selection patterns

`cloud:`, `region:` and `zone:` are deprecated in favor of `infra: <cloud>/<region>/<zone>`.
`any_of` lets the optimizer choose the order; `ordered` tries candidates in the order listed.

```yaml
# Prefer specific clouds in order
resources:
  accelerators: A100:8
  ordered:
    - infra: gcp/us-central1
    - infra: aws/us-west-2
    - infra: azure/westus2
```

### Wildcard regions

```yaml
resources:
  infra: aws/us-*  # Any US region (partial-name wildcard: unverified as of 2026-12-01)
  accelerators: A100:8
```

### Kubernetes + Cloud fallback

```yaml
resources:
  accelerators: A100:8
  any_of:
    - infra: k8s
    - infra: aws
    - infra: gcp
```

## Advanced Resource Configuration

### Instance type constraints

```yaml
resources:
  instance_type: p4d.24xlarge  # Specific instance
  # OR
  cpus: 32+
  memory: 128+
  accelerators: A100:8
```

### Disk configuration

```yaml
resources:
  disk_size: 500  # GB
  disk_tier: best  # low, medium, high, ultra, best
```

### Network tier

```yaml
resources:
  network_tier: best  # High-performance networking
```

## Production Managed Jobs

### Job configuration

```yaml
name: production-training

resources:
  accelerators: H100:8
  use_spot: true
  job_recovery:
    strategy: FAILOVER
    max_restarts_on_errors: 3   # also restart after user-code errors (non-zero exit)
```

### Controller scaling

For large-scale deployments (hundreds of jobs), size the jobs controller in `~/.sky/config.yaml`.
There is no `--controller-resources` flag, a task YAML cannot override this key, and it is
ignored in consolidation mode (the default for remote API servers):

```yaml
jobs:
  controller:
    resources:
      memory: 32+
```

### Static credentials

Use non-expiring credentials for controllers:

```bash
# AWS: Use IAM role or long-lived access keys
# GCP: Use service account JSON key
# Azure: Use service principal
```

## Advanced File Mounts

### Git repository workdir

```yaml
workdir:
  url: https://github.com/user/repo.git
  ref: main
  # For private repos, set GIT_TOKEN env var
```

### Multiple storage backends

```yaml
file_mounts:
  /data/s3:
    source: s3://my-bucket/data
    mode: MOUNT

  /data/gcs:
    source: gs://my-bucket/data
    mode: MOUNT

  /outputs:
    name: training-outputs
    store: s3
    mode: MOUNT_CACHED
```

### Rsync exclude patterns

```yaml
workdir: .

# Use .skyignore or .gitignore for excludes
```

Create `.skyignore`:
```
__pycache__/
*.pyc
.git/
.env
node_modules/
```

## Distributed Training Patterns

### PyTorch DDP

```yaml
num_nodes: 4

resources:
  accelerators: A100:8

run: |
  torchrun \
    --nnodes=$SKYPILOT_NUM_NODES \
    --nproc_per_node=$SKYPILOT_NUM_GPUS_PER_NODE \
    --node_rank=$SKYPILOT_NODE_RANK \
    --master_addr=$(echo "$SKYPILOT_NODE_IPS" | head -n1) \
    --master_port=12355 \
    train.py
```

### DeepSpeed

```yaml
num_nodes: 4

resources:
  accelerators: A100:8

setup: |
  pip install deepspeed

run: |
  # Create hostfile
  echo "$SKYPILOT_NODE_IPS" | awk '{print $1 " slots=8"}' > /tmp/hostfile

  deepspeed --hostfile=/tmp/hostfile \
    --num_nodes=$SKYPILOT_NUM_NODES \
    --num_gpus=$SKYPILOT_NUM_GPUS_PER_NODE \
    train.py --deepspeed ds_config.json
```

### Ray Train

```yaml
num_nodes: 4

resources:
  accelerators: A100:8

run: |
  # Head node starts Ray head
  if [ "${SKYPILOT_NODE_RANK}" == "0" ]; then
    ray start --head --port=6379
    # Wait for workers
    sleep 30
    python train_ray.py
  else
    ray start --address=$(echo "$SKYPILOT_NODE_IPS" | head -n1):6379
  fi
```

## Sky Serve Advanced

### Multi-replica serving

```yaml
service:
  readiness_probe:
    path: /health
    initial_delay_seconds: 60
    endpoint_probe_interval_seconds: 10

  replica_policy:
    min_replicas: 2          # two GPU replicas bill around the clock until `sky serve down`
    max_replicas: 20
    target_qps_per_replica: 5.0
    upscale_delay_seconds: 60
    downscale_delay_seconds: 300

  load_balancing_policy: round_robin  # or least_load (the default), instance_aware_least_load
```

### Blue-green deployment

Both versions bill while they run, and each publishes an endpoint: deploy only when the human asks.

```bash
# Deploy new version
sky serve up -n my-service-v2 service_v2.yaml

# Test new version (the endpoint is IP:port, shown by sky serve status)
curl "$(sky serve status --endpoint my-service-v2)/health"

# Switch traffic (update DNS/load balancer)
# Then terminate old version
sky serve down my-service-v1
```

### Service with multiple accelerator options

```yaml
service:
  replica_policy:
    min_replicas: 1
    max_replicas: 5

resources:
  accelerators:
    L40S: 1
    A100: 1
    A10G: 1
  ports: 8000          # a service needs exactly one replica port
  any_of:
    - infra: aws
    - infra: gcp
```

## Cost Optimization

### Spot instance strategies

```yaml
resources:
  accelerators: A100:8
  use_spot: true
  job_recovery:
    strategy: FAILOVER  # or EAGER_NEXT_REGION (the default)

# Always checkpoint for spot jobs
file_mounts:
  /checkpoints:
    name: spot-checkpoints
    store: s3
    mode: MOUNT_CACHED
```

### Reserved instance hints

```yaml
resources:
  accelerators: A100:8
  # SkyPilot considers reserved instances in cost calculation (unverified as of 2026-12-01)
```

### Budget constraints

```bash
# Dry run: prints the estimated cost per hour without provisioning anything
sky launch task.yaml --dryrun
```

```yaml
# Cap the per-instance price the optimizer may choose (USD per hour; compared against
# spot prices when use_spot: true)
resources:
  accelerators: A100:8
  max_hourly_cost: 50
```

## Kubernetes Integration

### Using existing clusters

```bash
# Configure kubeconfig
export KUBECONFIG=~/.kube/config

# Verify
sky check kubernetes
```

### Pod configuration

```yaml
resources:
  infra: k8s
  accelerators: A100:1

config:
  kubernetes:
    pod_config:
      spec:
        runtimeClassName: nvidia
        tolerations:
          - key: "nvidia.com/gpu"
            operator: "Exists"
            effect: "NoSchedule"
```

### Multi-cluster

```yaml
resources:
  any_of:
    - infra: k8s/cluster1    # k8s/<context-name>; cloud: and infra: together are rejected
    - infra: k8s/cluster2
    - infra: aws
```

## API Server Deployment

### Team setup

```bash
# Start an API server for a team. --deploy binds 0.0.0.0, which publishes it: only when the
# human asks, and with authentication turned on.
sky api start --deploy --enable-basic-auth

# Connect clients
sky api login --endpoint https://your-server:8000
```

### Authentication

Service accounts are created in the dashboard (Users > Service Accounts); there is no CLI command.

```bash
# Use the token in CI/CD (keep it in the CI secret store)
sky api login -e <ENDPOINT> --token <SERVICE_ACCOUNT_TOKEN>
# or
export SKYPILOT_SERVICE_ACCOUNT_TOKEN=...
sky api info
```

## Advanced CLI Patterns

### Parallel cluster operations

```bash
# Launch multiple clusters in parallel. Ten clusters bill at once; each tears itself down after
# 30 idle minutes. -d returns without streaming logs (there is no --detach); -y skips the prompt.
for i in {1..10}; do
  sky launch -y -d -i 30 --down -c cluster-$i task.yaml &
done
wait
```

### Batch job submission

```bash
# Submit many jobs (they bill in parallel: size the batch to the committed budget).
# -d returns after submission instead of streaming each job's logs; -y skips the prompt.
for config in configs/*.yaml; do
  name=$(basename $config .yaml)
  sky jobs launch -d -y -n $name $config
done

# Monitor all jobs
sky jobs queue
```

### Conditional execution

```yaml
run: |
  # Only run on head node
  if [ "${SKYPILOT_NODE_RANK}" == "0" ]; then
    python main.py
  else
    python worker.py
  fi
```

## Environment Management

### Environment variables

```yaml
envs:
  WANDB_PROJECT: my-project
  CUDA_VISIBLE_DEVICES: "0,1,2,3"

# Secrets (redacted in logs and the dashboard): names only. Supply the values at launch with
# --secret WANDB_API_KEY --secret HF_TOKEN, which copies them from your local environment.
secrets:
  WANDB_API_KEY: null
  HF_TOKEN: null
```

YAML `envs` are never filled from your local environment (`HF_TOKEN: $HF_TOKEN` does not work),
and a list such as `- HF_TOKEN` under `secrets:` is rejected by SkyPilot 0.14.

### Config overrides

A task's `config:` can override only some keys, for example `kubernetes.pod_config` (shown above)
or `docker.run_options`. The jobs controller's resources are not among them: set
`jobs.controller.resources` in `~/.sky/config.yaml` (see "Controller scaling").

## Monitoring and Observability

### Log streaming

```bash
# Stream logs
sky logs mycluster

# Follow specific job
sky logs mycluster 1

# Managed job logs (follows by default; --no-follow prints and exits)
sky jobs logs -n my-job
```

### Integration with W&B/MLflow

```yaml
envs:
  WANDB_PROJECT: my-project

secrets:
  WANDB_API_KEY: null   # supplied at launch with --secret WANDB_API_KEY

run: |
  wandb login $WANDB_API_KEY
  python train.py --wandb
```

## Debugging

### SSH access

```bash
# SSH to head node
ssh mycluster

# SSH to worker node
ssh mycluster-worker1

# Port forwarding
ssh -L 8080:localhost:8080 mycluster
```

### Interactive debugging

```bash
# Launch interactive cluster (bills until down; tears down after 30 idle minutes)
sky launch -c debug --gpus A100:1 -i 30 --down

# SSH and debug
ssh debug
```

### Job inspection

```bash
# View job queue
sky queue mycluster

# Cancel specific job
sky cancel mycluster 1

# View job details
sky logs mycluster 1
```
