#!/bin/bash
# =============================================================================
# setup_pi.sh — Run this ON a Raspberry Pi to install llama.cpp and dependencies.
#
# Usage (on the Pi):
#   bash setup_pi.sh
#
# Or from your laptop:
#   ssh pi@<pi-ip> 'bash -s' < scripts/setup_pi.sh
# =============================================================================
set -e

echo "=== Pi LLM Setup ==="
echo "Board: $(cat /proc/device-tree/model 2>/dev/null || echo 'Unknown')"
echo "RAM: $(free -m | awk '/^Mem:/{print $2}') MB"
echo ""

# Update packages
echo ">>> Updating packages..."
sudo apt-get update -qq

# Install build dependencies
echo ">>> Installing build dependencies..."
sudo apt-get install -y -qq build-essential cmake git wget python3 python3-pip

# Create directories
mkdir -p ~/pi-llm-models
mkdir -p ~/pi-llm-agent

# Clone and build llama.cpp
if [ -d ~/llama.cpp ]; then
    echo ">>> llama.cpp directory exists, pulling latest..."
    cd ~/llama.cpp
    git pull --quiet
else
    echo ">>> Cloning llama.cpp..."
    cd ~
    git clone --depth 1 https://github.com/ggerganov/llama.cpp.git
    cd ~/llama.cpp
fi

echo ">>> Building llama.cpp (this takes 5-15 minutes on a Pi)..."
mkdir -p build
cd build
cmake .. -DCMAKE_BUILD_TYPE=Release 2>&1 | tail -5
cmake --build . --config Release -j$(nproc) 2>&1 | tail -10

# Verify build
if [ -f bin/llama-cli ]; then
    echo ">>> llama.cpp built successfully!"
    # Create symlink so it's in PATH
    sudo ln -sf ~/llama.cpp/build/bin/llama-cli /usr/local/bin/llama-cli
    llama-cli --version 2>&1 | head -1
else
    echo ">>> WARNING: llama-cli not found after build. Check build output."
    # Check for older binary name
    if [ -f bin/main ]; then
        echo ">>> Found 'main' binary (older llama.cpp version)"
        sudo ln -sf ~/llama.cpp/build/bin/main /usr/local/bin/llama-cli
    fi
fi

echo ""
echo "=== Setup complete ==="
echo "Next steps:"
echo "  1. Deploy the edge agent from your laptop"
echo "  2. Download a model using the controller"
echo "  3. Run benchmarks!"
