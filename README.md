# Pi LLM Deployment — Adaptive Local LLM Deployment on Raspberry Pi

A research project that benchmarks and deploys quantized LLMs across Raspberry Pi boards,
automatically selecting the best model for each device based on hardware capabilities.

## Architecture

```
Laptop (Controller)              Raspberry Pi (Edge Agent)
┌─────────────────┐    SSH     ┌──────────────────┐
│  CLI             │──────────►│  agent.py         │
│  Board Registry  │           │  ├── sysinfo.py   │
│  Results Store   │◄──────────│  ├── benchmark.py  │
│  Model Selector  │   JSON    │  └── llama.cpp     │
└─────────────────┘            └──────────────────┘
```

The controller SSHes into each Pi, runs the edge agent, and collects results.
No daemons, no servers — just SSH and Python scripts.

## Hardware Tested

| Board | RAM | Role |
|-------|-----|------|
| Raspberry Pi 5 | 8 GB | Can run models up to ~3.8B params |
| Raspberry Pi 4 | 4 GB | Can run models up to ~1.1B params |

## Models

| Model | Params | Quant | Size | Min RAM |
|-------|--------|-------|------|---------|
| Qwen2.5-0.5B-Instruct | 0.5B | Q4_K_M | 400 MB | 1 GB |
| TinyLlama-1.1B-Chat | 1.1B | Q4_K_M | 670 MB | 2 GB |
| Phi-3-Mini-3.8B | 3.8B | Q4_0 | 2.2 GB | 4 GB |

## Quick Start

### 1. Set up a Raspberry Pi

SSH into your Pi and run:

```bash
# From your laptop — runs setup script on the Pi
ssh pi@<pi-ip> 'bash -s' < scripts/setup_pi.sh
```

This installs build tools, clones llama.cpp, and builds it (~10-15 min on Pi 5).

### 2. Register the board

```bash
cd PI_LLM_Deployment
python3 -m controller.cli register mypi5 192.168.1.100 pi pi5
```

### 3. Deploy the edge agent

```bash
python3 -m controller.cli deploy mypi5
```

### 4. Check system info

```bash
python3 -m controller.cli sysinfo mypi5
```

### 5. Download a model to the Pi

```bash
python3 -m controller.cli download-model mypi5 "Qwen2.5-0.5B-Instruct"
```

### 6. Run a benchmark

```bash
python3 -m controller.cli benchmark mypi5 "Qwen2.5-0.5B-Instruct"
```

### 7. Get model recommendation

```bash
python3 -m controller.cli select mypi5
```

### One-shot test

```bash
bash scripts/quick_test.sh mypi5 192.168.1.100 pi pi5
```

## All CLI Commands

```
register <name> <host> <user> <board_type>  — Register a Pi board (pi5, pi4)
remove <name>                                — Remove a board
boards                                       — List registered boards
deploy <name>                                — Deploy edge agent to a board
sysinfo <name>                               — Get system info from a board
download-model <name> <model_name>           — Download a model to a board
benchmark <name> <model_name>                — Run a benchmark on a board
benchmark-all <name>                         — Benchmark all compatible models
results [board_name]                         — View benchmark results
select <name>                                — Get model recommendation
select-all                                   — Recommendations for all boards
```

## Project Structure

```
PI_LLM_Deployment/
├── controller/          # Runs on your laptop
│   ├── cli.py           # CLI entry point
│   ├── ssh_runner.py    # SSH command execution
│   ├── registry.py      # Board registry (boards.json)
│   ├── results.py       # Results storage (JSON files)
│   └── selector.py      # Model selection algorithm
├── edge/                # Deployed to each Pi
│   ├── agent.py         # Edge agent entry point
│   ├── sysinfo.py       # Hardware info collector
│   └── benchmark.py     # llama.cpp benchmark runner
├── models/
│   └── registry.json    # Model definitions and URLs
├── configs/
│   └── boards.json      # Registered boards
├── results/             # Benchmark results (JSON)
└── scripts/
    ├── setup_pi.sh      # Install llama.cpp on a Pi
    ├── deploy_edge.sh   # Deploy edge agent via SCP
    └── quick_test.sh    # End-to-end test script
```

## Selection Algorithm

The v1 model selector uses a rule-based policy:

1. **RAM filter**: Exclude models that won't fit (model size × 1.3 > available RAM × 0.8)
2. **Latency filter**: Exclude models that are too slow for the token target
3. **Score**: Prefer the largest model tier, then the fastest tokens/sec
4. **Data source**: Uses actual benchmark data when available, otherwise estimates

## Metrics Collected

- Board name, type, hostname
- RAM total / free
- CPU info, temperature
- Model name and quantization
- Load time, time to first token
- Tokens per second
- Peak RAM usage estimate
- Success/failure status
