#!/bin/bash
# =============================================================================
# quick_test.sh — Quick end-to-end test from laptop to one Pi.
#
# Usage:
#   bash scripts/quick_test.sh <board_name> <host> <user> <board_type>
#
# Example:
#   bash scripts/quick_test.sh mypi5a 192.168.1.100 pi pi5
# =============================================================================
set -e

NAME=${1:?"Usage: quick_test.sh <board_name> <host> <user> <board_type>"}
HOST=${2:?"Provide the Pi hostname/IP"}
USER=${3:?"Provide the SSH username"}
TYPE=${4:?"Provide the board type (pi5, pi4)"}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

echo "=== Pi LLM Deployment — Quick Test ==="
echo "Board: $NAME ($TYPE) at $USER@$HOST"
echo ""

# Step 1: Register
echo ">>> Step 1: Registering board..."
python3 -m controller.cli register "$NAME" "$HOST" "$USER" "$TYPE"

# Step 2: Deploy edge agent
echo ""
echo ">>> Step 2: Deploying edge agent..."
python3 -m controller.cli deploy "$NAME"

# Step 3: Get system info
echo ""
echo ">>> Step 3: Getting system info..."
python3 -m controller.cli sysinfo "$NAME"

# Step 4: Download smallest model
echo ""
echo ">>> Step 4: Downloading Qwen2.5-0.5B (smallest model)..."
python3 -m controller.cli download-model "$NAME" "Qwen2.5-0.5B-Instruct"

# Step 5: Benchmark
echo ""
echo ">>> Step 5: Running benchmark..."
python3 -m controller.cli benchmark "$NAME" "Qwen2.5-0.5B-Instruct"

# Step 6: View results
echo ""
echo ">>> Step 6: Results..."
python3 -m controller.cli results "$NAME"

# Step 7: Model selection
echo ""
echo ">>> Step 7: Model recommendation..."
python3 -m controller.cli select "$NAME"

echo ""
echo "=== Quick test complete! ==="
