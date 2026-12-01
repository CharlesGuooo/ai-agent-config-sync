---
name: huggingface-community-evals
description: >-
  Run LLM evaluations of Hugging Face Hub models on local hardware with lm-evaluation-harness,
  inspect-ai or lighteval: backend choice (vLLM, Transformers, accelerate), smoke tests, seeds,
  chat templates, logged samples, and safe handling of code-execution tasks. Use for local
  benchmark runs: "跑评测", "lm-eval 跑 MMLU/GSM8K", "用 vLLM 评测模型". Not for HF Jobs
  orchestration, model-card PRs or publishing results.
compatibility: "paid — optional billed path, free by default: a local GPU with uv for vLLM/Transformers backends; HF_TOKEN only for gated models; the Inference Providers path is remote and billed per use, so only under a budget"
allowed-tools: Read Write Edit Bash
metadata:
  source: >-
    Vendored from huggingface/skills `skills/huggingface-community-evals` (Apache-2.0) at 386571e
    (upstream removed the skill on 2026-11-26). Modified here: hand-offs to skills that do not
    exist removed, an lm-evaluation-harness section written from its documentation, the
    Inference Providers path limited to budgeted use, sandboxing rules for code-execution tasks,
    and a note that lighteval's last release was 2025-11-24.
---

# Overview

This skill is for **running evaluations against models on the Hugging Face Hub on local hardware**.

It covers:
- `lm-evaluation-harness` (`lm_eval`) with local inference
- `inspect-ai` with local inference
- `lighteval` with local inference (last release 0.13.0 on 2025-11-24; check that it still installs against your stack before relying on it)
- choosing between `vllm`, Hugging Face Transformers, and `accelerate`
- smoke tests, task selection, and backend fallback strategy

It does **not** cover:
- Hugging Face Jobs orchestration
- model-card or `model-index` edits
- README table extraction
- Artificial Analysis imports
- `.eval_results` generation or publishing
- PR creation or community-evals automation

This skill stops at local evaluation. Running these scripts remotely, or publishing results to model cards or leaderboards, is a separate step the human decides on.

## Rules for any evaluation run

- If the project keeps run records, record each evaluation run (model and revision, task, harness version, seed, sample limit) before launching it.
- Pin the model revision (`revision=<commit>`) and record the harness version; scores move between harness releases.
- Keep `--log_samples` (lm-eval) or the inspect log: a score without its per-sample outputs cannot be audited.
- Tasks that execute model-written code (HumanEval, MBPP and similar) run untrusted code. Run them in a container or sandbox (inspect: `--sandbox docker`) unless the human accepts local execution; never on a machine holding credentials you care about.
- Smoke-test with a sample limit first; results from `--limit` / `--max-samples` runs are not benchmark scores.

> All paths below are relative to the directory containing this `SKILL.md`.

# When To Use Which Script

| Use case | Script |
|---|---|
| Local GPU eval with `lm-evaluation-harness` (`vllm` or Transformers) | no wrapper: `lm_eval run …` (Quick Start, Option A) |
| Remote `inspect-ai` eval on a Hub model via Inference Providers (billed) | `scripts/inspect_eval_uv.py` |
| Local GPU eval with `inspect-ai` using `vllm` or Transformers | `scripts/inspect_vllm_uv.py` |
| Local GPU eval with `lighteval` using `vllm` or `accelerate` | `scripts/lighteval_vllm_uv.py` |
| Extra command patterns | `examples/USAGE_EXAMPLES.md` |

# Prerequisites

- Prefer `uv run` for local execution.
- Set `HF_TOKEN` for gated/private models.
- For local GPU runs, verify GPU access before starting:

```bash
uv --version
hf auth whoami   # only needed for gated or private models; never print the token
nvidia-smi
```

If `nvidia-smi` is unavailable, stop and tell the human: the remaining options are the remote Inference Providers path (`scripts/inspect_eval_uv.py`, billed per use, only under a committed budget) or remote compute, both the human's call.

# Core Workflow

1. Choose the evaluation framework.
   - Use `lm-evaluation-harness` for the standard academic task suite (MMLU, GSM8K, HellaSwag, ARC, …) with logged samples and fixed seeds.
   - Use `inspect-ai` when you want explicit task control and inspect-native flows.
   - Use `lighteval` when the benchmark is naturally expressed as a lighteval task string (`task|num_fewshot`).
2. Choose the inference backend.
   - Prefer `vllm` for throughput on supported architectures.
   - Use Hugging Face Transformers (`--backend hf`) or `accelerate` as compatibility fallbacks.
3. Start with a smoke test.
   - `lm_eval`: add `--limit 10` or similar.
   - `inspect-ai`: add `--limit 10` or similar.
   - `lighteval`: add `--max-samples 10`.
4. Scale up only after the smoke test passes.
5. Remote execution is the human's decision; this skill does not orchestrate it.

# Quick Start

## Option A: lm-evaluation-harness on Local GPU

`lm_eval` runs the standard academic task suite directly, with no wrapper script. The commands below are checked against `lm-eval` 0.4.13 (install `"lm-eval[hf]"` or `"lm-eval[vllm]"`); `lm_eval --model …` without the `run` subcommand still works.

Transformers backend:

```bash
lm_eval run --model hf \
  --model_args pretrained=ORG/MODEL,revision=<40-char-commit>,dtype=bfloat16 \
  --tasks gsm8k --batch_size auto --limit 20 \
  --apply_chat_template --fewshot_as_multiturn \
  --gen_kwargs temperature=0,max_gen_toks=512 \
  --seed 0,1234,1234,1234 \
  --log_samples --output_path results/
```

vLLM backend:

```bash
lm_eval run --model vllm \
  --model_args pretrained=ORG/MODEL,revision=<commit>,tokenizer_revision=<commit>,dtype=bfloat16,tensor_parallel_size=1,gpu_memory_utilization=0.85,max_model_len=4096 \
  --tasks gsm8k --batch_size auto --limit 20 \
  --apply_chat_template --fewshot_as_multiturn \
  --gen_kwargs temperature=0 \
  --seed 0,1234,1234,1234 \
  --log_samples --output_path results/
```

- **Revision pinning**: `revision=` inside `--model_args` pins the weights to a commit; with vLLM also pass `tokenizer_revision=`. Record the commit and the `lm-eval` version with the scores.
- **`--seed`** takes four comma-separated seeds for python, numpy, torch and few-shot sampling (`None` leaves one unset), or one integer used for all four; the default is `0,1234,1234,1234`. Record it.
- **`--log_samples`** writes every prompt and model output next to the scores and fails without **`--output_path`**.
- **`--apply_chat_template`** formats prompts with the model's chat template (instruct models) and turns `--fewshot_as_multiturn` on; `--fewshot_as_multiturn` without it is an error. For base models drop both.
- **`--limit`** (a count, or a fraction below 1) is for smoke tests only: lm-eval itself warns that limited runs are not real metrics. Remove it for the run you report.
- `--gen_kwargs` overrides the task's generation settings. List task names with `lm-eval ls tasks`.
- **Code-execution tasks** (`humaneval*`, `mbpp*`, `cruxeval*`, `humaneval_*_infilling`, `longproc_*`) refuse to run without `--confirm_run_unsafe_code`, and `humaneval*` / `mbpp*` also need `HF_ALLOW_CODE_EVAL=1` in the environment. Together they make the harness execute model-written code on this machine, so use them only inside a container or sandbox, or with the human's explicit OK: see [Rules for any evaluation run](#rules-for-any-evaluation-run). lm-eval has no `--allow_code_execution` flag.

## Option B: inspect-ai via Hugging Face Inference Providers (remote, billed)

The model runs on a remote provider, so prompts leave the machine and usage is billed to the HF account. Use this path only when the project has committed a budget for it and the human agreed to remote inference.

Best when the model is already supported by Hugging Face Inference Providers and you want the lowest local setup overhead. Check first that a provider serves the model: `https://huggingface.co/api/models/<org>/<model>?expand[]=inferenceProviderMapping` must not return an empty mapping (base models such as `meta-llama/Llama-3.2-1B` had none on 2026-12-01).

```bash
uv run scripts/inspect_eval_uv.py \
  --model meta-llama/Llama-3.2-3B-Instruct \
  --task inspect_evals/mmlu_0_shot \
  --limit 20
```

Use this path when:
- a budget covers remote inference
- you do not need direct GPU control
- the task already exists in `inspect-evals`

## Option C: inspect-ai on Local GPU

Best when you need to load the Hub model directly, use `vllm`, or fall back to Transformers for unsupported architectures. The script passes backend settings to inspect as model args (`-M tensor_parallel_size=2`, `-M dtype=bfloat16`, `-M trust_remote_code=true`, …), since `inspect eval` has no flags of its own for them; `--revision <commit>` pins the model.

Local GPU:

```bash
uv run scripts/inspect_vllm_uv.py \
  --model meta-llama/Llama-3.2-1B \
  --task inspect_evals/gsm8k \
  --limit 20
```

Transformers fallback:

```bash
uv run scripts/inspect_vllm_uv.py \
  --model microsoft/phi-2 \
  --task inspect_evals/mmlu_0_shot \
  --backend hf \
  --trust-remote-code \
  --limit 20
```

## Option D: lighteval on Local GPU

Best when the task is naturally expressed as a `lighteval` task string (`task|num_fewshot`). The script pins `lighteval[accelerate,vllm]==0.13.0`, whose vllm extra pins `vllm>=0.10.0,<0.10.2`, so lighteval's vLLM backend cannot share an environment with a current vLLM: let `uv run` give the script its own environment. Since 0.13.0 a `suite|` prefix such as `leaderboard|` is ignored, so these are lighteval's own task configs, not the old Open LLM Leaderboard settings.

Local GPU:

```bash
uv run scripts/lighteval_vllm_uv.py \
  --model meta-llama/Llama-3.2-3B-Instruct \
  --tasks "mmlu|5,gsm8k|5" \
  --max-samples 20 \
  --use-chat-template
```

`accelerate` fallback:

```bash
uv run scripts/lighteval_vllm_uv.py \
  --model microsoft/phi-2 \
  --tasks "mmlu|5" \
  --backend accelerate \
  --trust-remote-code \
  --max-samples 20
```

lighteval 0.13.0 takes the model as one `MODEL_ARGS` string (`model_name=…,revision=…,dtype=…`), which the script builds from its options. It uses the chat template whenever the tokenizer has one; `--use-chat-template` / `--no-chat-template` force it on or off. The script always passes `--save-details`, so per-sample outputs are kept next to the scores.

# Remote Execution Boundary

This skill intentionally stops at **local execution and backend selection**. Running these scripts on Hugging Face Jobs or another remote service, picking remote hardware, or scheduling recurring runs is outside it, and spends money: only on the human's instruction and under a committed budget.

# Task Selection

`lm-evaluation-harness` examples (list all with `lm-eval ls tasks`):
- `gsm8k`
- `mmlu`
- `hellaswag`
- `arc_challenge`
- `winogrande`
- `humaneval_instruct` (executes model-written code; see the rules above)

`inspect-ai` examples (tasks from `inspect_evals` are namespaced; the scripts add the `inspect_evals/` prefix to a bare name):
- `inspect_evals/mmlu_0_shot` (or `inspect_evals/mmlu_5_shot`; there is no task named `mmlu`)
- `inspect_evals/gsm8k`
- `inspect_evals/hellaswag`
- `inspect_evals/arc_challenge`
- `inspect_evals/truthfulqa`
- `inspect_evals/winogrande`
- `inspect_evals/humaneval` (executes model-written code; see the rules above)

`lighteval` 0.13.0 task strings use `task|num_fewshot` (list all with `lighteval tasks list`):
- `mmlu|5`
- `gsm8k|5`
- `arc:challenge|25` (the task is named `arc:challenge`; `arc_challenge` is not found)
- `hellaswag|0`

The older `suite|task|num_fewshot` form still parses with a deprecation warning (the suite is ignored); the 4-part `suite|task|num_fewshot|truncate` form now fails. Multiple `lighteval` tasks can be comma-separated in `--tasks`.

# Backend Selection

- For `lm_eval`, prefer `--model vllm` for throughput and fall back to `--model hf` when `vllm` does not support the model.
- Prefer `inspect_vllm_uv.py --backend vllm` for fast GPU inference on supported architectures.
- Use `inspect_vllm_uv.py --backend hf` when `vllm` does not support the model.
- Prefer `lighteval_vllm_uv.py --backend vllm` for throughput on supported models.
- Use `lighteval_vllm_uv.py --backend accelerate` as the compatibility fallback.
- Use `inspect_eval_uv.py` when Inference Providers already cover the model and you do not need direct GPU control.

# Hardware Guidance

| Model size | Suggested local hardware |
|---|---|
| `< 3B` | consumer GPU / Apple Silicon / small dev GPU |
| `3B - 13B` | stronger local GPU |
| `13B+` | high-memory local GPU; otherwise ask the human about remote compute |

For smoke tests, prefer cheaper local runs plus `--limit` or `--max-samples`.

# Troubleshooting

- CUDA or vLLM OOM:
  - reduce `--batch-size` (lighteval accelerate) or `--batch_size` (lm_eval)
  - reduce `--gpu-memory-utilization` (scripts) or `gpu_memory_utilization=` in `--model_args` (lm_eval vLLM)
  - switch to a smaller model for the smoke test
- Model unsupported by `vllm`:
  - switch to `--model hf` for `lm_eval`
  - switch to `--backend hf` for `inspect-ai`
  - switch to `--backend accelerate` for `lighteval`
- Gated/private repo access fails:
  - verify `HF_TOKEN`
- Custom model code required:
  - add `--trust-remote-code` (scripts) or `--trust_remote_code` (lm_eval)

# Examples

See:
- `examples/USAGE_EXAMPLES.md` for local command patterns
- `scripts/inspect_eval_uv.py`
- `scripts/inspect_vllm_uv.py`
- `scripts/lighteval_vllm_uv.py`
