"""
Benchmark runner — runs llama.cpp inference and measures performance.
"""
import subprocess
import time
import os
import re


def find_llama_binary():
    """Find the llama.cpp CLI binary."""
    candidates = [
        "llama-cli",              # System-installed
        "/usr/local/bin/llama-cli",
        os.path.expanduser("~/llama.cpp/llama-cli"),
        os.path.expanduser("~/llama.cpp/build/bin/llama-cli"),
        # Older binary names
        "main",
        os.path.expanduser("~/llama.cpp/main"),
        os.path.expanduser("~/llama.cpp/build/bin/main"),
    ]
    for path in candidates:
        try:
            result = subprocess.run([path, "--version"], capture_output=True, timeout=5)
            if result.returncode == 0:
                return path
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return None


def get_ram_usage_mb():
    """Get current RAM usage snapshot."""
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemAvailable"):
                    return int(line.split()[1]) // 1024
    except Exception:
        return None


def run_benchmark(model_path, model_name, quantization, prompt, max_tokens=128):
    """
    Run a single benchmark: load model, generate tokens, measure everything.

    Returns a dict with all metrics.
    """
    binary = find_llama_binary()
    if not binary:
        return {
            "success": False,
            "model_name": model_name,
            "quantization": quantization,
            "error": "llama.cpp binary not found. Install it first (see setup.sh).",
        }

    if not os.path.exists(model_path):
        return {
            "success": False,
            "model_name": model_name,
            "quantization": quantization,
            "error": f"Model file not found: {model_path}",
        }

    # Get RAM before loading
    ram_before = get_ram_usage_mb()

    # Build command
    cmd = [
        binary,
        "-m", model_path,
        "-p", prompt,
        "-n", str(max_tokens),
        "--temp", "0.7",
        "-t", str(max(1, (os.cpu_count() or 2) - 1)),  # Leave 1 core free
        "--no-display-prompt",
        "-e",  # Escape sequences in prompt
    ]

    metrics = {
        "model_name": model_name,
        "quantization": quantization,
        "model_path": model_path,
        "prompt": prompt,
        "max_tokens": max_tokens,
    }

    try:
        print(f"Starting benchmark: {model_name} ({quantization})", flush=True)
        load_start = time.time()

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        first_token_time = None
        output_tokens = []
        gen_start = None

        # Read output character by character to detect first token
        stdout_text = ""
        stderr_text = ""

        # Wait for process to complete (with timeout)
        try:
            stdout_text, stderr_text = proc.communicate(timeout=300)
        except subprocess.TimeoutExpired:
            proc.kill()
            return {**metrics, "success": False, "error": "Benchmark timed out (300s)"}

        total_time = time.time() - load_start

        # Get RAM after
        ram_after = get_ram_usage_mb()

        # Parse llama.cpp timing output from stderr
        # llama.cpp prints timing info like:
        # llama_print_timings:        load time =    1234.56 ms
        # llama_print_timings:      sample time =     123.45 ms /   128 runs
        # llama_print_timings: prompt eval time =     234.56 ms /    10 tokens
        # llama_print_timings:        eval time =    5678.90 ms /   128 runs
        load_time = None
        prompt_eval_time = None
        eval_time = None
        eval_tokens = None
        prompt_tokens = None

        for line in stderr_text.split("\n"):
            if "load time" in line:
                m = re.search(r"load time\s*=\s*([\d.]+)\s*ms", line)
                if m:
                    load_time = float(m.group(1))
            elif "prompt eval time" in line:
                m = re.search(r"prompt eval time\s*=\s*([\d.]+)\s*ms\s*/\s*(\d+)", line)
                if m:
                    prompt_eval_time = float(m.group(1))
                    prompt_tokens = int(m.group(2))
            elif "eval time" in line and "prompt" not in line:
                m = re.search(r"eval time\s*=\s*([\d.]+)\s*ms\s*/\s*(\d+)", line)
                if m:
                    eval_time = float(m.group(1))
                    eval_tokens = int(m.group(2))

        # Calculate tokens/sec
        tokens_per_sec = 0
        if eval_time and eval_tokens and eval_time > 0:
            tokens_per_sec = eval_tokens / (eval_time / 1000.0)

        # Time to first token = load time + prompt eval time
        ttft = None
        if load_time is not None and prompt_eval_time is not None:
            ttft = (load_time + prompt_eval_time) / 1000.0
        elif load_time is not None:
            ttft = load_time / 1000.0

        # Peak RAM estimate
        peak_ram_mb = None
        if ram_before is not None and ram_after is not None:
            peak_ram_mb = ram_before - ram_after  # Available dropped by this much

        metrics.update({
            "success": proc.returncode == 0,
            "load_time_sec": round(load_time / 1000.0, 3) if load_time else None,
            "time_to_first_token_sec": round(ttft, 3) if ttft else None,
            "tokens_per_sec": round(tokens_per_sec, 2),
            "eval_tokens": eval_tokens,
            "total_time_sec": round(total_time, 2),
            "peak_ram_mb": peak_ram_mb,
            "output_preview": stdout_text[:200].strip(),
            "notes": "",
        })

        if proc.returncode != 0:
            metrics["error"] = stderr_text[-500:] if stderr_text else "Unknown error"
            metrics["notes"] = "Non-zero exit code"

        return metrics

    except Exception as e:
        return {**metrics, "success": False, "error": str(e)}
