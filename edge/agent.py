#!/usr/bin/env python3
"""
Edge agent — runs on each Raspberry Pi.
Accepts commands from the controller and returns JSON results.

Usage:
    python3 agent.py sysinfo
    python3 agent.py benchmark --model-path <path> --model-name <name> --quantization <q> --prompt <p> [--max-tokens N]
    python3 agent.py download --url <url> --filename <name>
"""
import sys
import json
import argparse
import os
import subprocess

from sysinfo import collect_sysinfo
from benchmark import run_benchmark

MODELS_DIR = os.path.expanduser("~/pi-llm-models")


def cmd_sysinfo(args):
    """Collect and return system information."""
    info = collect_sysinfo()
    print(json.dumps(info))


def cmd_benchmark(args):
    """Run a model benchmark."""
    result = run_benchmark(
        model_path=args.model_path,
        model_name=args.model_name,
        quantization=args.quantization,
        prompt=args.prompt,
        max_tokens=args.max_tokens,
    )
    print(json.dumps(result))


def cmd_download(args):
    """Download a model file."""
    os.makedirs(MODELS_DIR, exist_ok=True)
    dest = os.path.join(MODELS_DIR, args.filename)

    if os.path.exists(dest):
        size_mb = os.path.getsize(dest) // (1024 * 1024)
        print(json.dumps({"success": True, "message": f"Already exists ({size_mb} MB)", "path": dest}))
        return

    print(f"Downloading {args.filename}...", file=sys.stderr, flush=True)
    try:
        result = subprocess.run(
            ["wget", "-q", "--show-progress", "-O", dest, args.url],
            timeout=600,
        )
        if result.returncode == 0 and os.path.exists(dest):
            size_mb = os.path.getsize(dest) // (1024 * 1024)
            print(json.dumps({"success": True, "message": f"Downloaded ({size_mb} MB)", "path": dest}))
        else:
            print(json.dumps({"success": False, "error": "Download failed"}))
    except subprocess.TimeoutExpired:
        print(json.dumps({"success": False, "error": "Download timed out"}))
    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}))


def main():
    parser = argparse.ArgumentParser(description="Pi LLM Edge Agent")
    subparsers = parser.add_subparsers(dest="action")

    # sysinfo
    subparsers.add_parser("sysinfo", help="Collect system information")

    # benchmark
    bench_parser = subparsers.add_parser("benchmark", help="Run model benchmark")
    bench_parser.add_argument("--model-path", required=True)
    bench_parser.add_argument("--model-name", required=True)
    bench_parser.add_argument("--quantization", required=True)
    bench_parser.add_argument("--prompt", required=True)
    bench_parser.add_argument("--max-tokens", type=int, default=128)

    # download
    dl_parser = subparsers.add_parser("download", help="Download a model")
    dl_parser.add_argument("--url", required=True)
    dl_parser.add_argument("--filename", required=True)

    args = parser.parse_args()

    if args.action == "sysinfo":
        cmd_sysinfo(args)
    elif args.action == "benchmark":
        cmd_benchmark(args)
    elif args.action == "download":
        cmd_download(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
