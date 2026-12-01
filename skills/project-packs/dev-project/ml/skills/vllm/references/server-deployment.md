# Server Deployment Patterns

## Contents
- Docker deployment
- Kubernetes deployment
- Load balancing with Nginx
- Multi-node distributed serving
- Production configuration examples
- Health checks and monitoring

## Docker deployment

**Basic Dockerfile**:
```dockerfile
FROM nvidia/cuda:12.1.0-devel-ubuntu22.04

RUN apt-get update && apt-get install -y python3-pip
RUN pip install vllm

EXPOSE 8000

CMD ["vllm", "serve", "meta-llama/Llama-3.1-8B-Instruct", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--gpu-memory-utilization", "0.9"]
```

vLLM 0.34 requires Python 3.11-3.14, but Ubuntu 22.04's `python3` is 3.10, so `pip install vllm`
fails in this image as written: install a newer Python first, or start from the official
`vllm/vllm-openai` image.

**Build and run** (the container listens on all interfaces; publish the port on loopback only):
```bash
docker build -t vllm-server .
docker run --gpus all --ipc=host -p 127.0.0.1:8000:8000 -e HF_TOKEN vllm-server
```

**Docker Compose** (metrics are served at `/metrics` on the API port):
```yaml
version: '3.8'
services:
  vllm:
    image: vllm/vllm-openai:v0.34.0
    command: >
      --model meta-llama/Llama-3.1-8B-Instruct
      --gpu-memory-utilization 0.9
    environment:
      - HF_TOKEN            # passed through from the host for gated models
    ports:
      - "127.0.0.1:8000:8000"
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
```

## Kubernetes deployment

**Deployment manifest**:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-server
spec:
  replicas: 2
  selector:
    matchLabels:
      app: vllm
  template:
    metadata:
      labels:
        app: vllm
    spec:
      containers:
      - name: vllm
        image: vllm/vllm-openai:v0.34.0
        args:
          - "--model=meta-llama/Llama-3.1-8B-Instruct"
          - "--gpu-memory-utilization=0.9"
        # Gated models also need an HF_TOKEN env var taken from a Kubernetes Secret.
        resources:
          limits:
            nvidia.com/gpu: 1
        ports:
        - containerPort: 8000   # API and /metrics
          name: http
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 60
          periodSeconds: 30
---
apiVersion: v1
kind: Service
metadata:
  name: vllm-service
spec:
  selector:
    app: vllm
  ports:
  - port: 8000
    targetPort: 8000
    name: http
  # ClusterIP keeps the service inside the cluster. type: LoadBalancer publishes it (and usually
  # bills a cloud load balancer): use it only when the human asks, together with --api-key.
  type: ClusterIP
```

## Load balancing with Nginx

**Nginx configuration**:
```nginx
upstream vllm_backend {
    least_conn;  # Route to least-loaded server
    server localhost:8001;
    server localhost:8002;
    server localhost:8003;
}

server {
    listen 127.0.0.1:80;   # loopback only, unless the human asks for remote access

    location / {
        proxy_pass http://vllm_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;

        # Timeouts for long-running inference
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }

    # Metrics: each vLLM instance serves its own /metrics on its API port, so point
    # Prometheus at localhost:8001-8003 directly rather than through this proxy.
}
```

**Start multiple vLLM instances**:
```bash
# Terminal 1
vllm serve MODEL --host 127.0.0.1 --port 8001 --tensor-parallel-size 1

# Terminal 2
vllm serve MODEL --host 127.0.0.1 --port 8002 --tensor-parallel-size 1

# Terminal 3
vllm serve MODEL --host 127.0.0.1 --port 8003 --tensor-parallel-size 1

# Start Nginx
nginx -c /path/to/nginx.conf
```

## Multi-node distributed serving

For models too large for single node (here 2 nodes x 8 GPUs). vLLM does not read `MASTER_ADDR`,
`RANK` or `WORLD_SIZE`; pass the topology as flags (vLLM 0.34 `docs/serving/parallelism_scaling.md`):

**Node 1** (head, serves the API):
```bash
vllm serve meta-llama/Llama-2-70b-hf \
  --host 127.0.0.1 \
  --tensor-parallel-size 8 --pipeline-parallel-size 2 \
  --nnodes 2 --node-rank 0 \
  --master-addr 192.168.1.10
```

**Node 2** (worker, no API server):
```bash
vllm serve meta-llama/Llama-2-70b-hf \
  --tensor-parallel-size 8 --pipeline-parallel-size 2 \
  --nnodes 2 --node-rank 1 \
  --master-addr 192.168.1.10 --headless
```

The alternative runtime is Ray: start a Ray cluster across the nodes, then run a single
`vllm serve ... --distributed-executor-backend ray` on the head node.

## Production configuration examples

Prefix caching and chunked prefill are on by default in vLLM 0.34; the flags below only make that explicit.

**High throughput** (batch-heavy workload):
```bash
vllm serve MODEL \
  --host 127.0.0.1 \
  --max-num-seqs 512 \
  --gpu-memory-utilization 0.95 \
  --enable-prefix-caching \
  --trust-remote-code
```

**Low latency** (interactive workload):
```bash
vllm serve MODEL \
  --host 127.0.0.1 \
  --max-num-seqs 64 \
  --gpu-memory-utilization 0.85 \
  --enable-chunked-prefill
```

**Memory-constrained** (40GB GPU for 70B model) (unverified as of 2026-12-01):
```bash
vllm serve TheBloke/Llama-2-70B-AWQ \
  --host 127.0.0.1 \
  --quantization awq \
  --tensor-parallel-size 1 \
  --gpu-memory-utilization 0.95 \
  --max-model-len 4096
```

## Health checks and monitoring

**Health check endpoint**:
```bash
curl http://localhost:8000/health
# Returns HTTP 200 with an empty body (503 once the engine has died)
```

**Readiness check** (wait for model loaded):
```bash
#!/bin/bash
until curl -f http://localhost:8000/health; do
    echo "Waiting for vLLM to be ready..."
    sleep 5
done
echo "vLLM is ready!"
```

**Prometheus scraping**:
```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'vllm'
    static_configs:
      - targets: ['localhost:8000']   # the API port also serves /metrics
    metrics_path: '/metrics'
    scrape_interval: 15s
```

**Grafana dashboard** (key metrics):
- Requests per second: `rate(vllm:request_success_total[5m])`
- TTFT p50: `histogram_quantile(0.5, vllm:time_to_first_token_seconds_bucket)`
- TTFT p99: `histogram_quantile(0.99, vllm:time_to_first_token_seconds_bucket)`
- KV cache usage: `vllm:kv_cache_usage_perc`
- Active requests: `vllm:num_requests_running`
