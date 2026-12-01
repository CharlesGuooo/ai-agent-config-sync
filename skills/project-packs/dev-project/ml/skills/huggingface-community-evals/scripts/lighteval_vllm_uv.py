# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "lighteval[accelerate,vllm]==0.13.0",
#     "torch>=2.0.0",
#     "transformers>=4.40.0",
#     "accelerate>=0.30.0",
# ]
# ///

"""
Entry point script for running lighteval evaluations with local GPU backends.

This script runs evaluations using vLLM or accelerate on custom HuggingFace models.
It is separate from inference provider scripts and evaluates models directly on local hardware.

lighteval 0.13.0 (released 2025-11-24, still the latest on 2026-12-01) takes the model as a
single MODEL_ARGS string ("model_name=<id>,revision=<commit>,dtype=bfloat16,...") and the tasks
as "task|num_fewshot". Backend settings (dtype, tensor parallelism, memory fraction, batch size,
remote code, chat template, system prompt) are keys in MODEL_ARGS, not CLI flags; this script
builds that string from its own options. Its vllm extra pins vllm>=0.10.0,<0.10.2, so lighteval's
vLLM backend cannot share an environment with a current vLLM: run it in this script's own uv env.

Usage (standalone):
    uv run scripts/lighteval_vllm_uv.py --model "meta-llama/Llama-3.2-1B" --tasks "mmlu|5"

"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from typing import Optional


def setup_environment() -> None:
    """Configure environment variables for HuggingFace authentication."""
    hf_token = os.getenv("HF_TOKEN")
    if hf_token:
        os.environ.setdefault("HUGGING_FACE_HUB_TOKEN", hf_token)
        os.environ.setdefault("HF_HUB_TOKEN", hf_token)


def build_model_args(
    model_id: str,
    revision: str,
    dtype: Optional[str],
    trust_remote_code: bool,
    chat_template: Optional[bool],
    system_prompt: Optional[str],
    extra: dict,
) -> str:
    """Build lighteval's comma-separated key=value MODEL_ARGS string."""
    if system_prompt is not None and ("," in system_prompt or "=" in system_prompt):
        sys.exit("lighteval splits MODEL_ARGS on ',' and '=': the system prompt cannot contain either.")
    pairs: dict = {"model_name": model_id, "revision": revision}
    if dtype:
        pairs["dtype"] = dtype
    pairs.update(extra)
    if trust_remote_code:
        pairs["trust_remote_code"] = True
    if chat_template is not None:
        # Default (unset): lighteval uses the chat template whenever the tokenizer has one.
        pairs["override_chat_template"] = chat_template
    if system_prompt:
        pairs["system_prompt"] = system_prompt
    return ",".join(f"{key}={value}" for key, value in pairs.items())


def run_lighteval(
    backend: str,
    model_args: str,
    tasks: str,
    output_dir: Optional[str],
    max_samples: Optional[int],
) -> None:
    """Run `lighteval <backend> MODEL_ARGS TASKS` with per-sample details saved."""
    setup_environment()

    cmd = [
        "lighteval",
        backend,
        model_args,
        tasks,
        # Keep per-sample outputs: a score without them cannot be audited
        "--save-details",
    ]

    if output_dir:
        cmd.extend(["--output-dir", output_dir])

    if max_samples:
        cmd.extend(["--max-samples", str(max_samples)])

    print(f"Running: {' '.join(cmd)}")

    try:
        subprocess.run(cmd, check=True)
        print("Evaluation complete.")
    except subprocess.CalledProcessError as exc:
        print(f"Evaluation failed with exit code {exc.returncode}", file=sys.stderr)
        sys.exit(exc.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run lighteval evaluations with vLLM or accelerate backend on custom HuggingFace models",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run MMLU evaluation with vLLM
  uv run scripts/lighteval_vllm_uv.py --model meta-llama/Llama-3.2-1B --tasks "mmlu|5"

  # Run with accelerate backend instead of vLLM
  uv run scripts/lighteval_vllm_uv.py --model meta-llama/Llama-3.2-1B --tasks "mmlu|5" --backend accelerate

  # Force the chat template on (the default uses it whenever the tokenizer has one)
  uv run scripts/lighteval_vllm_uv.py --model meta-llama/Llama-3.2-1B-Instruct --tasks "mmlu|5" --use-chat-template

  # Run with limited samples for testing, pinned to a model commit
  uv run scripts/lighteval_vllm_uv.py --model meta-llama/Llama-3.2-1B --tasks "mmlu|5" --max-samples 10 --revision <commit>

Task format (lighteval 0.13.0):
  Tasks use the format: "task|num_fewshot"
  - mmlu|5 (MMLU with 5-shot, all subjects)
  - hellaswag|0 (HellaSwag zero-shot)
  - gsm8k|5 (GSM8K with 5-shot)
  - arc:challenge|25 (ARC-Challenge; the task is named arc:challenge, not arc_challenge)
  - Multiple tasks: "mmlu|5,gsm8k|5"
  The old "suite|task|num_fewshot" form still parses with a deprecation warning (the suite is
  ignored); the 4-part "suite|task|num_fewshot|truncate" form now fails. List tasks with
  `lighteval tasks list`.
        """,
    )

    parser.add_argument(
        "--model",
        required=True,
        help="HuggingFace model ID (e.g., meta-llama/Llama-3.2-1B)",
    )
    parser.add_argument(
        "--tasks",
        required=True,
        help="Task specification (e.g., 'mmlu|5' or 'mmlu|5,gsm8k|5')",
    )
    parser.add_argument(
        "--backend",
        choices=["vllm", "accelerate"],
        default="vllm",
        help="Inference backend to use (default: vllm)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory for evaluation results (lighteval's default: results)",
    )
    parser.add_argument(
        "--max-samples",
        type=int,
        default=None,
        help="Limit number of samples per task (useful for testing)",
    )
    parser.add_argument(
        "--revision",
        default="main",
        help="Model commit to pin (recommended; record it with the results). Default: main",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1,
        help="Batch size for evaluation (accelerate only; vLLM batches on its own, default: 1)",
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
        help="Data type for model weights (default: auto; accelerate maps auto to bfloat16)",
    )
    parser.add_argument(
        "--trust-remote-code",
        action="store_true",
        help="Allow executing remote code from model repository",
    )
    chat = parser.add_mutually_exclusive_group()
    chat.add_argument(
        "--use-chat-template",
        dest="chat_template",
        action="store_const",
        const=True,
        default=None,
        help="Force the chat template on (default: used whenever the tokenizer has one)",
    )
    chat.add_argument(
        "--no-chat-template",
        dest="chat_template",
        action="store_const",
        const=False,
        help="Force the chat template off (e.g. for base models whose tokenizer ships one)",
    )
    parser.add_argument(
        "--system-prompt",
        default=None,
        help="System prompt for chat models (no commas or '=' signs: lighteval splits MODEL_ARGS on them)",
    )

    args = parser.parse_args()

    if args.backend == "vllm":
        extra = {
            "tensor_parallel_size": args.tensor_parallel_size,
            "gpu_memory_utilization": args.gpu_memory_utilization,
        }
        dtype = args.dtype
    else:
        extra = {"batch_size": args.batch_size}
        dtype = args.dtype if args.dtype != "auto" else "bfloat16"

    model_args = build_model_args(
        model_id=args.model,
        revision=args.revision,
        dtype=dtype,
        trust_remote_code=args.trust_remote_code,
        chat_template=args.chat_template,
        system_prompt=args.system_prompt,
        extra=extra,
    )

    run_lighteval(
        backend=args.backend,
        model_args=model_args,
        tasks=args.tasks,
        output_dir=args.output_dir,
        max_samples=args.max_samples,
    )


if __name__ == "__main__":
    main()
