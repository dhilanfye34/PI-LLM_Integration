"""
Results storage — saves and loads benchmark results as JSON files.
"""
import json
import os
from datetime import datetime
from controller.config import RESULTS_DIR


def save_result(board_name, result_data):
    """Save a benchmark result to a JSON file."""
    os.makedirs(RESULTS_DIR, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{board_name}_{timestamp}.json"
    filepath = os.path.join(RESULTS_DIR, filename)

    result_data["board_name"] = board_name
    result_data["timestamp"] = datetime.now().isoformat()

    with open(filepath, "w") as f:
        json.dump(result_data, f, indent=2)

    print(f"Result saved to {filepath}")
    return filepath


def load_all_results():
    """Load all benchmark results."""
    results = []
    if not os.path.exists(RESULTS_DIR):
        return results

    for filename in sorted(os.listdir(RESULTS_DIR)):
        if filename.endswith(".json"):
            filepath = os.path.join(RESULTS_DIR, filename)
            with open(filepath, "r") as f:
                results.append(json.load(f))
    return results


def load_board_results(board_name):
    """Load results for a specific board."""
    return [r for r in load_all_results() if r.get("board_name") == board_name]


def print_results(results):
    """Pretty-print benchmark results."""
    if not results:
        print("No results found.")
        return

    print(f"\n{'Board':<15} {'Model':<25} {'Quant':<8} {'Tok/s':<8} {'TTFT(s)':<8} {'Load(s)':<8} {'RAM MB':<8} {'OK':<5}")
    print("-" * 100)
    for r in results:
        metrics = r.get("metrics", r)
        print(
            f"{r.get('board_name', '?'):<15} "
            f"{metrics.get('model_name', '?'):<25} "
            f"{metrics.get('quantization', '?'):<8} "
            f"{metrics.get('tokens_per_sec', '?'):<8} "
            f"{metrics.get('time_to_first_token_sec', '?'):<8} "
            f"{metrics.get('load_time_sec', '?'):<8} "
            f"{metrics.get('peak_ram_mb', '?'):<8} "
            f"{'yes' if metrics.get('success') else 'no':<5}"
        )
    print()
