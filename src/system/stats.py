"""Raspberry Pi health numbers, read from /proc and /sys (None when unavailable)."""
import os
import shutil
import socket


def _read(path):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return None


def cpu_temp():
    raw = _read("/sys/class/thermal/thermal_zone0/temp")
    return int(raw) / 1000 if raw else None


def memory():
    """(used_mb, total_mb) using MemAvailable, like `free`."""
    raw = _read("/proc/meminfo")
    if not raw:
        return None
    info = {ln.split(":")[0]: int(ln.split()[1]) for ln in raw.splitlines() if ":" in ln}
    total, avail = info.get("MemTotal"), info.get("MemAvailable")
    if not total or avail is None:
        return None
    return (total - avail) // 1024, total // 1024


def disk():
    """(used_gb, total_gb) of the root filesystem."""
    try:
        u = shutil.disk_usage("/")
    except OSError:
        return None
    return u.used / 1e9, u.total / 1e9


def uptime_seconds():
    raw = _read("/proc/uptime")
    return int(float(raw.split()[0])) if raw else None


def ip_address():
    """Local IP used to reach the network (no packet is actually sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


class CpuMeter:
    """CPU usage (%) between two calls, from /proc/stat."""

    def __init__(self):
        self._prev = None

    def percent(self):
        raw = _read("/proc/stat")
        if not raw:
            return None
        vals = [int(v) for v in raw.splitlines()[0].split()[1:]]
        idle, total = vals[3] + vals[4], sum(vals)  # idle + iowait
        prev, self._prev = self._prev, (idle, total)
        if not prev or total == prev[1]:
            return None
        return 100 * (1 - (idle - prev[0]) / (total - prev[1]))


def format_uptime(seconds):
    d, h, m = seconds // 86400, seconds % 86400 // 3600, seconds % 3600 // 60
    if d:
        return f"{d} j {h} h"
    return f"{h} h {m:02d}" if h else f"{m} min"
