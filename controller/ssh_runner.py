"""
SSH runner — executes commands on remote Pis over SSH.
"""
import subprocess
import json
import os
from controller.config import REMOTE_AGENT_DIR, EDGE_DIR


def ssh_cmd(host, user, command, port=22, timeout=300):
    """Run a command on a remote Pi via SSH and return stdout."""
    ssh_args = [
        "ssh",
        "-o", "ConnectTimeout=10",
        "-o", "StrictHostKeyChecking=accept-new",
        "-p", str(port),
        f"{user}@{host}",
        command,
    ]
    try:
        result = subprocess.run(
            ssh_args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            return {"success": False, "error": result.stderr.strip(), "stdout": result.stdout.strip()}
        return {"success": True, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "SSH command timed out"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def scp_upload(host, user, local_path, remote_path, port=22):
    """Upload a file or directory to a remote Pi."""
    scp_args = [
        "scp",
        "-o", "ConnectTimeout=10",
        "-o", "StrictHostKeyChecking=accept-new",
        "-P", str(port),
        "-r",
        local_path,
        f"{user}@{host}:{remote_path}",
    ]
    try:
        result = subprocess.run(scp_args, capture_output=True, text=True, timeout=60)
        return result.returncode == 0
    except Exception as e:
        print(f"SCP error: {e}")
        return False


def deploy_edge_agent(host, user, port=22):
    """Deploy the edge agent files to a Pi."""
    print(f"Deploying edge agent to {user}@{host}...")

    # Create remote directory
    ssh_cmd(host, user, f"mkdir -p {REMOTE_AGENT_DIR}", port)

    # Upload edge agent files
    ok = scp_upload(host, user, EDGE_DIR + "/", f"{REMOTE_AGENT_DIR}/", port)
    if ok:
        print("Edge agent deployed successfully.")
    else:
        print("Failed to deploy edge agent.")
    return ok


def run_remote_agent(host, user, action, port=22, extra_args="", timeout=300):
    """Run the edge agent on a remote Pi and parse JSON output."""
    cmd = f"cd {REMOTE_AGENT_DIR} && python3 agent.py {action} {extra_args}"
    result = ssh_cmd(host, user, cmd, port, timeout=timeout)

    if not result["success"]:
        return {"success": False, "error": result.get("error", "Unknown error")}

    # Parse JSON from stdout — the agent outputs a JSON object as its last line
    stdout = result["stdout"]
    try:
        # Find the last JSON object in output (agent may print status lines before it)
        lines = stdout.strip().split("\n")
        for line in reversed(lines):
            line = line.strip()
            if line.startswith("{"):
                return json.loads(line)
        return {"success": False, "error": "No JSON found in agent output", "raw": stdout}
    except json.JSONDecodeError as e:
        return {"success": False, "error": f"JSON parse error: {e}", "raw": stdout}
