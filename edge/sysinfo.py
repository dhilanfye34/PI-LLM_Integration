"""
System info collector for Raspberry Pi.
Gathers hardware details and returns them as a dict.
"""
import os
import platform
import subprocess


def get_cpu_info():
    """Get CPU model and core count."""
    info = {"cores": os.cpu_count() or 0, "model": "unknown", "architecture": platform.machine()}
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("Model") or line.startswith("model name"):
                    info["model"] = line.split(":")[1].strip()
                    break
    except FileNotFoundError:
        pass
    return info


def get_board_type():
    """Detect Raspberry Pi model."""
    try:
        with open("/proc/device-tree/model", "r") as f:
            model = f.read().strip().rstrip("\x00")
            return model
    except FileNotFoundError:
        return "Unknown board"


def get_ram_info():
    """Get RAM total and available in MB."""
    try:
        with open("/proc/meminfo", "r") as f:
            meminfo = {}
            for line in f:
                parts = line.split(":")
                if len(parts) == 2:
                    key = parts[0].strip()
                    val = parts[1].strip().split()[0]  # Value in kB
                    meminfo[key] = int(val)
        total_mb = meminfo.get("MemTotal", 0) // 1024
        free_mb = meminfo.get("MemAvailable", meminfo.get("MemFree", 0)) // 1024
        return {"total_mb": total_mb, "free_mb": free_mb}
    except FileNotFoundError:
        return {"total_mb": 0, "free_mb": 0}


def get_storage_info():
    """Get free disk space on root partition in MB."""
    try:
        stat = os.statvfs("/")
        free_mb = (stat.f_bavail * stat.f_frsize) // (1024 * 1024)
        total_mb = (stat.f_blocks * stat.f_frsize) // (1024 * 1024)
        return {"total_mb": total_mb, "free_mb": free_mb}
    except Exception:
        return {"total_mb": 0, "free_mb": 0}


def get_temperature():
    """Get CPU temperature in Celsius."""
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            temp_mc = int(f.read().strip())
            return round(temp_mc / 1000.0, 1)
    except (FileNotFoundError, ValueError):
        return None


def get_llama_cpp_version():
    """Check if llama.cpp is installed and get version."""
    try:
        result = subprocess.run(
            ["llama-cli", "--version"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip().split("\n")[0]
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Try alternative binary name
    try:
        result = subprocess.run(
            ["./llama-cli", "--version"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip().split("\n")[0]
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return None


def collect_sysinfo():
    """Collect all system information."""
    ram = get_ram_info()
    storage = get_storage_info()
    cpu = get_cpu_info()
    temp = get_temperature()
    llama_version = get_llama_cpp_version()

    return {
        "success": True,
        "hostname": platform.node(),
        "board_model": get_board_type(),
        "cpu_model": cpu["model"],
        "cpu_cores": cpu["cores"],
        "cpu_arch": cpu["architecture"],
        "ram_total_mb": ram["total_mb"],
        "ram_free_mb": ram["free_mb"],
        "storage_total_mb": storage["total_mb"],
        "storage_free_mb": storage["free_mb"],
        "cpu_temp_c": temp,
        "python_version": platform.python_version(),
        "llama_cpp_installed": llama_version is not None,
        "llama_cpp_version": llama_version,
        "os": platform.platform(),
    }
