#!/bin/bash
# =============================================================================
# deploy_edge.sh — Deploy the edge agent to a Raspberry Pi from your laptop.
#
# Usage:
#   bash scripts/deploy_edge.sh <user> <host> [port]
#
# Example:
#   bash scripts/deploy_edge.sh pi 192.168.1.100
#   bash scripts/deploy_edge.sh pi mypi5.local 22
# =============================================================================
set -e

USER=${1:?"Usage: deploy_edge.sh <user> <host> [port]"}
HOST=${2:?"Usage: deploy_edge.sh <user> <host> [port]"}
PORT=${3:-22}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
EDGE_DIR="$PROJECT_DIR/edge"
REMOTE_DIR="~/pi-llm-agent"

echo "Deploying edge agent to $USER@$HOST:$PORT"
echo "  Local: $EDGE_DIR"
echo "  Remote: $REMOTE_DIR"

# Create remote directory
ssh -p "$PORT" -o ConnectTimeout=10 "$USER@$HOST" "mkdir -p $REMOTE_DIR"

# Copy edge agent files
scp -P "$PORT" -o ConnectTimeout=10 \
    "$EDGE_DIR/agent.py" \
    "$EDGE_DIR/sysinfo.py" \
    "$EDGE_DIR/benchmark.py" \
    "$USER@$HOST:$REMOTE_DIR/"

echo "Edge agent deployed successfully."
echo ""
echo "Test it:"
echo "  ssh -p $PORT $USER@$HOST 'cd $REMOTE_DIR && python3 agent.py sysinfo'"
