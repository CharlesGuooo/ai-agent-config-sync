# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "inspect-ai>=0.3.292",
#     "inspect-evals>=0.30.0",
#     "vllm>=0.4.0",
#     "torch>=2.0.0",
#     "transformers>=4.40.0",
# ]
# ///

"""
Entry point script for running inspect-ai evaluations with vLLM or HuggingFace Transformers backend.

This script runs evaluations on custom HuggingFace models using local GPU inference,
separate from inference provider scripts (which use external APIs).

Usage (standalone):
    uv run scripts/inspect_vllm_uv.py --model "meta-llama/Llama-3.2-1B" --task "inspect_evals/gsm8k"

Model backends:
    - vllm: Fast inference with vLLM (recommended for large models)
    - hf: HuggingFace Transformers backend (broader model compatibility)

Backend settings reach inspect as model args (`-M key=value`); `inspect eval` has no
--tensor-parallel-size / --gpu-memory-utilization / --dtype / --trust-remote-code / --device
options. For vllm, inspect starts `vllm serve` and turns each `-M key=value` into a
`--key-with-dashes value` server flag. For hf, the model args go to `from_pretrained`.

Tasks from the inspect_evals package are namespaced (inspect_evals/gsm8k); a bare name such as
"gsm8k" is expanded to "inspect_evals/gsm8k", while a registry name or local task file is passed
through unchanged.

Verified against inspect-ai 0.3.292, inspect_evals 0.30.0 and vLLM 0.34.0 on 2026-12-01.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional


def setup_environment() -> None:
    """Configure environment variables for HuggingFace authentication."""
    hf_token = os.getenv("HF_TOKEN")
    if hf_token:
        os.environ.setdefault("HUGGING_FACE_HUB_TOKEN", hf_token)
        os.environ.setdefault("HF_HUB_TOKEN", hf_token)


def resolve_task(task: str) -> str:
    """Namespace a bare inspect_evals task name; leave registry names and file paths alone."""
    if "/" in task or "\\" in task or task.endswith(".py") or Path(task).exists():
        return task
    return f"inspect_evals/{task}"


def model_args(pairs: dict) -> list[str]:
    """Render {"tensor_parallel_size": 2} as ["-M", "tensor_parallel_size=2"], skipping None values."""
    out: list[str] = []
    for key, value in pairs.items():
        if value is None:
            continue
        if isinstance(value, bool):
            value = "true" if value else "false"
        out.extend(["-M", f"{key}={value}"])
    return out


def run_inspect(cmd: list[str]) -> None:
    print(f"Running: {' '.join(cmd)}")

    try:
        subprocess.run(cmd, check=True)
        print("Evaluation complete.")
    except subprocess.CalledProcessError as exc:
        print(f"Evaluation failed with exit code {exc.returncode}", file=sys.stderr)
        sys.exit(exc.returncode)


def run_inspect_vllm(
    model_id: str,
    task: str,
    limit: Optional[int] = None,
    max_connections: int = 4,
    temperature: float = 0.0,
    tensor_parallel_size: int = 1,
    gpu_memory_utilization: float = 0.8,
    dtype: str = "auto",
    revision: Optional[str] = None,
    trust_remote_code: bool = False,
    log_level: str = "info",
) -> None:
    """
    Run inspect-ai evaluation with vLLM backend.

    Args:
        model_id: HuggingFace model ID
        task: inspect-ai task to execute (e.g., "inspect_evals/gsm8k")
        limit: Limit number of samples to evaluate
        max_connections: Maximum concurrent connections
        temperature: Sampling temperature
        tensor_parallel_size: Number of GPUs for tensor parallelism
        gpu_memory_utilization: GPU memory fraction
        dtype: Data type (auto, float16, bfloat16)
        revision: Model commit to pin (vllm serve --revision)
        trust_remote_code: Allow remote code execution
        log_level: Logging level
    """
    setup_environment()

    cmd = [
        "inspect",
        "eval",
        resolve_task(task),
        "--model",
        f"vllm/{model_id}",
        "--log-level",
        log_level,
        "--max-connections",
        str(max_connections),
        # vLLM supports temperature=0 unlike HF inference providers
        "--temperature",
        str(temperature),
    ]

    cmd.extend(
        model_args(
            {
                "tensor_parallel_size": tensor_parallel_size if tensor_parallel_size != 1 else None,
                "gpu_memory_utilization": gpu_memory_utilization,
                "dtype": dtype if dtype != "auto" else None,
                "revision": revision,
                "trust_remote_code": True if trust_remote_code else None,
            }
        )
    )

    if limit:
        cmd.extend(["--limit", str(limit)])

    run_inspect(cmd)


def run_inspect_hf(
    model_id: str,
    task: str,
    limit: Optional[int] = None,
    max_connections: int = 1,
    temperature: float = 0.001,
    device: str = "auto",
    dtype: str = "auto",
    revision: Optional[str] = None,
    trust_remote_code: bool = False,
    log_level: str = "info",
) -> None:
    """
    Run inspect-ai evaluation with HuggingFace Transformers backend.

    Use this when vLLM doesn't support the model architecture.

    Args:
        model_id: HuggingFace model ID
        task: inspect-ai task to execute
        limit: Limit number of samples
        max_connections: Maximum concurrent connections (keep low for memory)
        temperature: Sampling temperature
        device: Device to use (auto, cuda:0, cpu)
        dtype: Data type
        revision: Model commit to pin (applies to the weights; the tokenizer loads from the default branch)
        trust_remote_code: Allow remote code execution
        log_level: Logging level
    """
    setup_environment()

    cmd = [
        "inspect",
        "eval",
        resolve_task(task),
        "--model",
        f"hf/{model_id}",
        "--log-level",
        log_level,
        "--max-connections",
        str(max_connections),
        "--temperature",
        str(temperature),
    ]

    cmd.extend(
        model_args(
            {
                "device": device if device != "auto" else None,
                "dtype": dtype if dtype != "auto" else None,
                "revision": revision,
                "trust_remote_code": True if trust_remote_code else None,
            }
        )
    )

    if limit:
        cmd.extend(["--limit", str(limit)])

    run_inspect(cmd)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run inspect-ai evaluations with vLLM or HuggingFace Transformers on custom models",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run MMLU (0-shot) with vLLM backend
  uv run scripts/inspect_vllm_uv.py --model meta-llama/Llama-3.2-1B --task inspect_evals/mmlu_0_shot

  # Run with HuggingFace Transformers backend
  uv run scripts/inspect_vllm_uv.py --model meta-llama/Llama-3.2-1B --task inspect_evals/mmlu_0_shot --backend hf

  # Run with limited samples for testing, pinned to a model commit
  uv run scripts/inspect_vllm_uv.py --model meta-llama/Llama-3.2-1B --task inspect_evals/gsm8k --limit 10 --revision <commit>

  # Run on multiple GPUs with tensor parallelism
  uv run scripts/inspect_vllm_uv.py --model meta-llama/Llama-3.1-70B --task inspect_evals/mmlu_0_shot --tensor-parallel-size 4

Available tasks (from inspect_evals; a bare name gets the inspect_evals/ prefix):
  - inspect_evals/mmlu_0_shot, inspect_evals/mmlu_5_shot: Massive Multitask Language Understanding
  - inspect_evals/gsm8k: Grade School Math
  - inspect_evals/hellaswag: Common sense reasoning
  - inspect_evals/arc_challenge, inspect_evals/arc_easy: AI2 Reasoning Challenge
  - inspect_evals/truthfulqa: TruthfulQA benchmark
  - inspect_evals/winogrande: Winograd Schema Challenge
  - inspect_evals/humaneval: Code generation (HumanEval; executes model-written code)

        """,
    )

    parser.add_argument(
        "--model",
        required=True,
        help="HuggingFace model ID (e.g., meta-llama/Llama-3.2-1B)",
    )
    parser.add_argument(
        "--task",
        required=True,
        help="inspect-ai task to execute (e.g., inspect_evals/gsm8k or mmlu_0_shot)",
    )
    parser.add_argument(
        "--backend",
        choices=["vllm", "hf"],
        default="vllm",
        help="Model backend (default: vllm)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of samples to evaluate",
    )
    parser.add_argument(
        "--max-connections",
        type=int,
        default=None,
        help="Maximum concurrent connections (default: 4 for vllm, 1 for hf)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Sampling temperature (default: 0.0 for vllm, 0.001 for hf)",
    )
    parser.add_argument(
        "--tensor-parallel-size",
        type=int,
        default=1,
        help="Number of GPUs for tensor parallelism (vLLM only, default: 1)",
    )
    parser.add_argument(
        "--gpu-memory-utilization",
        type=float,
        default=0.8,
        help="GPU memory fraction to use (vLLM only, default: 0.8)",
    )
    parser.add_argument(
        "--dtype",
        default="auto",
        choices=["auto", "float16", "bfloat16", "float32"],
        help="Data type for model weights (default: auto)",
    )
    parser.add_argument(
        "--device",
        default="auto",
        help="Device for HF backend (auto, cuda:0, cpu)",
    )
    parser.add_argument(
        "--revision",
        default=None,
        help="Model commit to pin (recommended; record it with the results)",
    )
    parser.add_argument(
        "--trust-remote-code",
        action="store_true",
        help="Allow executing remote code from model repository",
    )
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["debug", "info", "warning", "error"],
        help="Logging level (default: info)",
    )

    args = parser.parse_args()

    if args.backend == "vllm":
        run_inspect_vllm(
            model_id=args.model,
            task=args.task,
            limit=args.limit,
            max_connections=args.max_connections or 4,
            temperature=args.temperature if args.temperature is not None else 0.0,
            tensor_parallel_size=args.tensor_parallel_size,
            gpu_memory_utilization=args.gpu_memory_utilization,
            dtype=args.dtype,
            revision=args.revision,
            trust_remote_code=args.trust_remote_code,
            log_level=args.log_level,
        )
    else:
        run_inspect_hf(
            model_id=args.model,
            task=args.task,
            limit=args.limit,
            max_connections=args.max_connections or 1,
            temperature=args.temperature if args.temperature is not None else 0.001,
            device=args.device,
            dtype=args.dtype,
            revision=args.revision,
            trust_remote_code=args.trust_remote_code,
            log_level=args.log_level,
        )


if __name__ == "__main__":
    main()
