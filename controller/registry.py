"""
Board registry — tracks which Pis are registered and their connection info.
"""
import json
import os
from controller.config import BOARDS_FILE


def load_boards():
    with open(BOARDS_FILE, "r") as f:
        return json.load(f)


def save_boards(data):
    with open(BOARDS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def register_board(name, host, user, board_type, ssh_port=22):
    """Register a new Pi board."""
    data = load_boards()
    data["boards"][name] = {
        "host": host,
        "user": user,
        "board_type": board_type,
        "ssh_port": ssh_port,
    }
    save_boards(data)
    print(f"Registered board '{name}': {user}@{host} ({board_type})")


def remove_board(name):
    """Remove a board from the registry."""
    data = load_boards()
    if name in data["boards"]:
        del data["boards"][name]
        save_boards(data)
        print(f"Removed board '{name}'")
    else:
        print(f"Board '{name}' not found")


def list_boards():
    """List all registered boards."""
    data = load_boards()
    if not data["boards"]:
        print("No boards registered yet.")
        print("Register one with: python -m controller.cli register <name> <host> <user> <board_type>")
        return
    print(f"\n{'Name':<15} {'Host':<20} {'User':<10} {'Type':<10} {'Port':<6}")
    print("-" * 65)
    for name, info in data["boards"].items():
        print(f"{name:<15} {info['host']:<20} {info['user']:<10} {info['board_type']:<10} {info.get('ssh_port', 22):<6}")
    print()


def get_board(name):
    """Get info for a specific board."""
    data = load_boards()
    return data["boards"].get(name)
