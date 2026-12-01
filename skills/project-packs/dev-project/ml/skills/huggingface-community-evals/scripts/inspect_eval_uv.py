# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "inspect-ai>=0.3.292",
#     "inspect-evals>=0.30.0",
#     "openai",
# ]
# ///

"""
Run an inspect-ai evaluation against a model served by Hugging Face Inference Providers.

This path is remote and billed per use: prompts leave the machine and usage is charged to the
HF account behind HF_TOKEN. Use it only under a committed budget and with the human's agreement.

Tasks come from the inspect_evals package and are namespaced (inspect_evals/gsm8k,
inspect_evals/mmlu_0_shot). A bare name such as "gsm8k" is expanded to "inspect_evals/gsm8k";
a registry name or a path to a local task file is passed through unchanged.

The model must be served by at least one provider. Check before spending:
https://huggingface.co/api/models/<org>/<model>?expand[]=inferenceProviderMapping
(an empty mapping means no provider serves it).

Usage:
    uv run scripts/inspect_eval_uv.py --model meta-llama/Llama-3.2-3B-Instruct --task mmlu_0_shot --limit 20

Verified against inspect-ai 0.3.292 and inspect_evals 0.30.0 on 2026-12-01.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def resolve_task(task: str) -> str:
    """Namespace a bare inspect_evals task name; leave registry names and file paths alone."""
    if "/" in task or "\\" in task or task.endswith(".py") or Path(task).exists():
        return task
    return f"inspect_evals/{task}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run an inspect-ai eval through Hugging Face Inference Providers (remote, billed)"
    )
    parser.add_argument(
        "--model",
        required=True,
        help="Hub model ID served by an Inference Provider; may end in :fastest, :cheapest or :<provider>",
    )
    parser.add_argument(
        "--task",
        required=True,
        help="inspect_evals task, e.g. inspect_evals/gsm8k or mmlu_0_shot (bare names get the inspect_evals/ prefix)",
    )
    parser.add_argument("--limit", type=int, default=None, help="Limit number of samples (smoke tests only)")
    parser.add_argument("--log-dir", default=None, help="Directory for inspect logs (inspect's default: ./logs)")
    parser.add_argument(
        "--sandbox",
        default=None,
        help="Override the task's sandbox, e.g. docker. Default: the task's own setting. "
        "'local' runs model-written code on this machine: only with the human's explicit OK.",
    )
    args = parser.parse_args()

    # Ensure downstream libraries can read the token passed as a secret
    hf_token = os.getenv("HF_TOKEN")
    if hf_token:
        os.environ.setdefault("HUGGING_FACE_HUB_TOKEN", hf_token)
        os.environ.setdefault("HF_HUB_TOKEN", hf_token)

    cmd = [
        "inspect",
        "eval",
        resolve_task(args.task),
        "--model",
        f"hf-inference-providers/{args.model}",
        "--log-level",
        "info",
        # One request at a time: gentle on provider rate limits and on the budget
        "--max-connections",
        "1",
        # Set a small positive temperature (HF doesn't allow temperature=0) (unverified as of 2026-12-01)
        "--temperature",
        "0.001",
    ]

    if args.sandbox:
        cmd.extend(["--sandbox", args.sandbox])

    if args.limit:
        cmd.extend(["--limit", str(args.limit)])

    if args.log_dir:
        cmd.extend(["--log-dir", args.log_dir])

    print(f"Running: {' '.join(cmd)}")

    try:
        subprocess.run(cmd, check=True)
        print("Evaluation complete.")
    except subprocess.CalledProcessError as exc:
        print(f"Evaluation failed with exit code {exc.returncode}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
