"""
Central controller CLI — main entry point.

Usage:
    python -m controller.cli <command> [args]

Commands:
    register <name> <host> <user> <board_type>  — Register a Pi board
    remove <name>                                — Remove a board
    boards                                       — List registered boards
    deploy <name>                                — Deploy edge agent to a board
    sysinfo <name>                               — Get system info from a board
    benchmark <name> <model_name>                — Run a benchmark on a board
    benchmark-all <name>                         — Benchmark all compatible models
    results [board_name]                         — View benchmark results
    select <name>                                — Get model recommendation for a board
    select-all                                   — Get recommendations for all boards
    download-model <name> <model_name>           — Download a model to a board
"""
import sys
import json
from controller.registry import register_board, remove_board, list_boards, get_board, load_boards
from controller.ssh_runner import deploy_edge_agent, run_remote_agent
from controller.results import save_result, load_all_results, load_board_results, print_results
from controller.selector import select_model, load_model_registry
from controller.config import REMOTE_MODELS_DIR


def cmd_register(args):
    if len(args) < 4:
        print("Usage: register <name> <host> <user> <board_type>")
        print("  board_type: pi5, pi4, pi3")
        print("  Example: register mypi5 192.168.1.100 pi pi5")
        return
    name, host, user, board_type = args[0], args[1], args[2], args[3]
    port = int(args[4]) if len(args) > 4 else 22
    register_board(name, host, user, board_type, port)


def cmd_deploy(args):
    if len(args) < 1:
        print("Usage: deploy <board_name>")
        return
    board = get_board(args[0])
    if not board:
        print(f"Board '{args[0]}' not found. Run 'boards' to see registered boards.")
        return
    deploy_edge_agent(board["host"], board["user"], board.get("ssh_port", 22))


def cmd_sysinfo(args):
    if len(args) < 1:
        print("Usage: sysinfo <board_name>")
        return
    board = get_board(args[0])
    if not board:
        print(f"Board '{args[0]}' not found.")
        return

    print(f"Getting system info from {args[0]}...")
    result = run_remote_agent(board["host"], board["user"], "sysinfo", board.get("ssh_port", 22))

    if result.get("success"):
        print(json.dumps(result, indent=2))
        save_result(args[0], {"action": "sysinfo", "metrics": result})
    else:
        print(f"Error: {result.get('error', 'Unknown error')}")
        if "raw" in result:
            print(f"Raw output: {result['raw']}")


def cmd_download_model(args):
    if len(args) < 2:
        print("Usage: download-model <board_name> <model_name>")
        return
    board = get_board(args[0])
    if not board:
        print(f"Board '{args[0]}' not found.")
        return

    registry = load_model_registry()
    model = None
    for m in registry["models"]:
        if m["name"].lower() == args[1].lower() or m["file"].lower() == args[1].lower():
            model = m
            break
    if not model:
        print(f"Model '{args[1]}' not found in registry. Available models:")
        for m in registry["models"]:
            print(f"  - {m['name']}")
        return

    print(f"Downloading {model['name']} ({model['size_mb']} MB) to {args[0]}...")
    print("This may take a while...")
    result = run_remote_agent(
        board["host"], board["user"],
        f"download --url '{model['url']}' --filename '{model['file']}'",
        board.get("ssh_port", 22),
        timeout=600,
    )

    if result.get("success"):
        print(f"Model downloaded successfully to {args[0]}")
    else:
        print(f"Error: {result.get('error', 'Unknown')}")


def cmd_benchmark(args):
    if len(args) < 2:
        print("Usage: benchmark <board_name> <model_name>")
        return
    board = get_board(args[0])
    if not board:
        print(f"Board '{args[0]}' not found.")
        return

    registry = load_model_registry()
    model = None
    for m in registry["models"]:
        if m["name"].lower() == args[1].lower():
            model = m
            break
    if not model:
        print(f"Model '{args[1]}' not found. Available:")
        for m in registry["models"]:
            print(f"  - {m['name']}")
        return

    prompt = registry.get("benchmark_prompt", "Hello")
    max_tokens = registry.get("benchmark_max_tokens", 128)

    print(f"Benchmarking {model['name']} on {args[0]}...")
    print(f"  Model file: {model['file']}")
    print(f"  Prompt: {prompt[:60]}...")
    print(f"  Max tokens: {max_tokens}")
    print("  This may take several minutes on first run...\n")

    result = run_remote_agent(
        board["host"], board["user"],
        f"benchmark --model-path '{REMOTE_MODELS_DIR}/{model['file']}' "
        f"--model-name '{model['name']}' "
        f"--quantization '{model['quantization']}' "
        f"--prompt '{prompt}' "
        f"--max-tokens {max_tokens}",
        board.get("ssh_port", 22),
        timeout=600,
    )

    if result.get("success"):
        print("Benchmark completed!")
        print(json.dumps(result, indent=2))
        save_result(args[0], {"action": "benchmark", "metrics": result})
    else:
        print(f"Benchmark failed: {result.get('error', 'Unknown')}")
        if "raw" in result:
            print(f"Raw output:\n{result['raw']}")
        save_result(args[0], {"action": "benchmark", "metrics": {
            "model_name": model["name"],
            "success": False,
            "error": result.get("error", "Unknown"),
        }})


def cmd_benchmark_all(args):
    if len(args) < 1:
        print("Usage: benchmark-all <board_name>")
        return
    board = get_board(args[0])
    if not board:
        print(f"Board '{args[0]}' not found.")
        return

    registry = load_model_registry()
    for model in registry["models"]:
        print(f"\n{'='*60}")
        cmd_benchmark([args[0], model["name"]])


def cmd_results(args):
    if args:
        results = load_board_results(args[0])
        # Filter to only benchmark results
        bench_results = [r for r in results if r.get("action") == "benchmark"]
        print_results(bench_results)
    else:
        results = load_all_results()
        bench_results = [r for r in results if r.get("action") == "benchmark"]
        print_results(bench_results)


def cmd_select(args):
    if len(args) < 1:
        print("Usage: select <board_name>")
        return
    board = get_board(args[0])
    if not board:
        print(f"Board '{args[0]}' not found.")
        return

    # Try to get live sysinfo
    sysinfo = None
    print(f"Fetching live system info from {args[0]}...")
    result = run_remote_agent(board["host"], board["user"], "sysinfo", board.get("ssh_port", 22))
    if result.get("success"):
        sysinfo = result

    select_model(args[0], board, sysinfo=sysinfo)


def cmd_select_all(args):
    data = load_boards()
    for name, info in data["boards"].items():
        select_model(name, info)
        print()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1]
    args = sys.argv[2:]

    commands = {
        "register": cmd_register,
        "remove": lambda a: remove_board(a[0]) if a else print("Usage: remove <name>"),
        "boards": lambda a: list_boards(),
        "deploy": cmd_deploy,
        "sysinfo": cmd_sysinfo,
        "download-model": cmd_download_model,
        "benchmark": cmd_benchmark,
        "benchmark-all": cmd_benchmark_all,
        "results": cmd_results,
        "select": cmd_select,
        "select-all": cmd_select_all,
    }

    if command in commands:
        commands[command](args)
    else:
        print(f"Unknown command: {command}")
        print(__doc__)


if __name__ == "__main__":
    main()
