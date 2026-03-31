"""
Configuration paths and defaults for the controller.
"""
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARDS_FILE = os.path.join(PROJECT_ROOT, "configs", "boards.json")
MODELS_FILE = os.path.join(PROJECT_ROOT, "models", "registry.json")
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")
EDGE_DIR = os.path.join(PROJECT_ROOT, "edge")

# Where the edge agent lives on the Pi after deployment
REMOTE_AGENT_DIR = "~/pi-llm-agent"
REMOTE_MODELS_DIR = "~/pi-llm-models"
