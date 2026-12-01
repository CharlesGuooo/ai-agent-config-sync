# Usage Examples

This document provides practical examples for **running evaluations locally** against Hugging Face Hub models.

## What this skill covers

- `lm-evaluation-harness` (`lm_eval`) local runs: the verified commands are in `SKILL.md`, Quick Start, Option A
- `inspect-ai` local runs
- `inspect-ai` with `vllm` or Transformers backends
- `lighteval` local runs with `vllm` or `accelerate`
- smoke tests and backend fallback patterns

## What this skill does NOT cover

- `model-index`
- `.eval_results`
- community eval publication workflows
- model-card PR creation
- Hugging Face Jobs orchestration

Running these scripts remotely is outside this skill and is the human's decision.

## Setup

```bash
# from the directory that holds this skill's SKILL.md
# HF_TOKEN only for gated/private models: prefer `hf auth login` over exporting a token
uv --version
```

For local GPU runs:

```bash
nvidia-smi
```

## inspect-ai examples

Tasks from `inspect_evals` are namespaced (`inspect_evals/gsm8k`, `inspect_evals/mmlu_0_shot`); the scripts add the prefix to a bare name.

### Quick smoke test (remote Inference Providers: billed, only under a budget)

The model must be served by a provider (check `https://huggingface.co/api/models/<org>/<model>?expand[]=inferenceProviderMapping`).

```bash
uv run scripts/inspect_eval_uv.py \
  --model meta-llama/Llama-3.2-3B-Instruct \
  --task inspect_evals/mmlu_0_shot \
  --limit 10
```

### Local GPU with vLLM

```bash
uv run scripts/inspect_vllm_uv.py \
  --model meta-llama/Llama-3.1-8B-Instruct \
  --task inspect_evals/gsm8k \
  --limit 20
```

### Transformers fallback

```bash
uv run scripts/inspect_vllm_uv.py \
  --model microsoft/phi-2 \
  --task inspect_evals/mmlu_0_shot \
  --backend hf \
  --trust-remote-code \
  --limit 20
```

## lighteval examples

lighteval 0.13.0 task strings are `task|num_fewshot` (`mmlu|5`, `gsm8k|5`, `arc:challenge|25`, `hellaswag|0`); a `suite|` prefix is ignored with a deprecation warning.

### Single task

```bash
uv run scripts/lighteval_vllm_uv.py \
  --model meta-llama/Llama-3.2-3B-Instruct \
  --tasks "mmlu|5" \
  --max-samples 20
```

### Multiple tasks

```bash
uv run scripts/lighteval_vllm_uv.py \
  --model meta-llama/Llama-3.2-3B-Instruct \
  --tasks "mmlu|5,gsm8k|5" \
  --max-samples 20 \
  --use-chat-template
```

### accelerate fallback

```bash
uv run scripts/lighteval_vllm_uv.py \
  --model microsoft/phi-2 \
  --tasks "mmlu|5" \
  --backend accelerate \
  --trust-remote-code \
  --max-samples 20
```

## When local hardware is not enough

Stop and tell the human. Remote compute is their call and needs a budget.
