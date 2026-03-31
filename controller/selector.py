"""
Model selection algorithm — picks the best model for each board.

Strategy (rule-based, v1):
1. Filter models that fit in the board's available RAM (with safety margin)
2. Among those, prefer the largest model that meets the latency target
3. If we have benchmark data, use actual tokens/sec; otherwise estimate from tier
"""
import json
from controller.config import MODELS_FILE
from controller.results import load_board_results


def load_model_registry():
    with open(MODELS_FILE, "r") as f:
        return json.load(f)


def select_model(board_name, board_info, sysinfo=None, latency_target_ms=120000):
    """
    Select the best model for a given board.

    Args:
        board_name: Name of the board
        board_info: Dict with board_type, host, etc.
        sysinfo: System info dict from edge agent (optional)
        latency_target_ms: Max acceptable time for generating benchmark_max_tokens
    """
    registry = load_model_registry()
    models = registry["models"]
    max_tokens = registry.get("benchmark_max_tokens", 128)

    # Determine available RAM
    if sysinfo and sysinfo.get("success"):
        ram_total_mb = sysinfo.get("ram_total_mb", 0)
        ram_free_mb = sysinfo.get("ram_free_mb", 0)
        # Use 80% of free RAM as the budget (leave headroom for OS)
        ram_budget_mb = int(ram_free_mb * 0.80)
    else:
        # Estimate from board type
        ram_estimates = {"pi5": 8192, "pi4": 4096, "pi3": 1024}
        ram_total_mb = ram_estimates.get(board_info.get("board_type", ""), 2048)
        ram_budget_mb = int(ram_total_mb * 0.60)  # Conservative without real data

    print(f"\nModel selection for '{board_name}':")
    print(f"  Board type: {board_info.get('board_type', 'unknown')}")
    print(f"  RAM total: {ram_total_mb} MB")
    print(f"  RAM budget: {ram_budget_mb} MB")
    print(f"  Latency target: {latency_target_ms} ms for {max_tokens} tokens")

    # Check for existing benchmark results
    bench_results = load_board_results(board_name)
    bench_lookup = {}
    for r in bench_results:
        m = r.get("metrics", r)
        if m.get("success"):
            bench_lookup[m.get("model_name")] = m

    # Score each model
    candidates = []
    for model in models:
        # RAM filter
        if model["size_mb"] * 1.3 > ram_budget_mb:  # 1.3x for runtime overhead
            print(f"  SKIP {model['name']}: needs ~{int(model['size_mb']*1.3)} MB, budget is {ram_budget_mb} MB")
            continue

        # Check benchmark data if available
        if model["name"] in bench_lookup:
            bench = bench_lookup[model["name"]]
            tps = bench.get("tokens_per_sec", 0)
            est_latency_ms = (max_tokens / tps * 1000) if tps > 0 else 999999
            score = model["tier"] * 100 + tps  # Prefer bigger model, then faster
            source = "benchmark"
        else:
            # Estimate: Pi5 ~10 tok/s for 0.5B, ~5 for 1B, ~2 for 3.8B
            base_tps = {"pi5": 8.0, "pi4": 4.0, "pi3": 1.0}.get(board_info.get("board_type", ""), 2.0)
            est_tps = base_tps / (model["params_b"] ** 0.7)  # Sub-linear scaling
            est_latency_ms = (max_tokens / est_tps * 1000) if est_tps > 0 else 999999
            tps = est_tps
            score = model["tier"] * 100  # No benchmark bonus
            source = "estimate"

        # Latency filter
        if est_latency_ms > latency_target_ms:
            print(f"  SKIP {model['name']}: est. latency {int(est_latency_ms)} ms > target {latency_target_ms} ms")
            continue

        candidates.append({
            "model": model,
            "score": score,
            "tokens_per_sec": round(tps, 2),
            "est_latency_ms": int(est_latency_ms),
            "source": source,
        })
        print(f"  OK   {model['name']}: score={score:.0f}, tok/s={tps:.1f} ({source}), latency~{int(est_latency_ms)}ms")

    if not candidates:
        print("  No suitable model found for this board.")
        return None

    # Pick highest scoring
    best = max(candidates, key=lambda c: c["score"])
    print(f"\n  >>> Recommended: {best['model']['name']} ({best['model']['quantization']})")
    print(f"      Tokens/sec: {best['tokens_per_sec']} ({best['source']})")
    print(f"      Est. latency: {best['est_latency_ms']} ms")
    return best
