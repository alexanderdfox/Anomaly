from __future__ import annotations

import hashlib
import os
import platform
import re
import resource
import subprocess
import tracemalloc
from dataclasses import dataclass
from pathlib import Path

from .disk_integrity import Snapshot


@dataclass
class RamSnapshotConfig:
    pid: int
    max_regions: int = 5000

    def validate(self) -> None:
        if self.pid < 1:
            raise ValueError("pid must be >= 1")
        if self.max_regions < 1:
            raise ValueError("max_regions must be >= 1")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def _snapshot_linux(pid: int, max_regions: int) -> Snapshot:
    maps_path = Path(f"/proc/{pid}/maps")
    if not maps_path.exists():
        raise ValueError(f"/proc maps not found for pid {pid}")

    blocks: dict[str, str] = {}
    lines = maps_path.read_text(encoding="utf-8", errors="replace").splitlines()
    for idx, line in enumerate(lines[:max_regions]):
        parts = line.split()
        region = parts[0] if parts else f"region_{idx}"
        perms = parts[1] if len(parts) > 1 else "----"
        pathname = parts[5] if len(parts) > 5 else "[anon]"
        key = f"{idx}:{region}:{perms}:{pathname}"
        blocks[key] = _sha(line)

    return Snapshot(
        metadata={
            "mode": "ram",
            "platform": "linux",
            "pid": pid,
            "region_count": len(blocks),
            "max_regions": max_regions,
            "version": 1,
        },
        blocks=blocks,
    )


def _snapshot_macos(pid: int, max_regions: int) -> Snapshot:
    # vmmap exposes real process virtual memory regions on macOS.
    result = subprocess.run(
        ["vmmap", "-summary", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return _snapshot_macos_fallback_ps(pid)

    lines = result.stdout.splitlines()
    blocks: dict[str, str] = {}
    # Keep only region-ish lines to reduce noise.
    pattern = re.compile(r"^\s*[A-Za-z].*?(\d+(\.\d+)?[KMG]?)")
    region_idx = 0
    for line in lines:
        if not line.strip():
            continue
        if pattern.search(line):
            key = f"{region_idx}:{line.strip().split()[0]}"
            blocks[key] = _sha(line.strip())
            region_idx += 1
            if region_idx >= max_regions:
                break

    if not blocks:
        return _snapshot_macos_fallback_ps(pid)

    return Snapshot(
        metadata={
            "mode": "ram",
            "platform": "darwin",
            "pid": pid,
            "region_count": len(blocks),
            "max_regions": max_regions,
            "version": 1,
        },
        blocks=blocks,
    )


def _snapshot_macos_fallback_ps(pid: int) -> Snapshot:
    # Fallback when vmmap is blocked by permissions.
    try:
        result = subprocess.run(
            ["ps", "-o", "pid=,rss=,vsz=,pcpu=,pmem=,etime=,comm=", "-p", str(pid)],
            capture_output=True,
            text=True,
            check=False,
        )
    except PermissionError:
        return _snapshot_self_runtime(pid)
    if result.returncode != 0:
        raise ValueError(f"ps failed for pid {pid}: {result.stderr.strip()}")

    line = result.stdout.strip()
    if not line:
        raise ValueError(f"no process found for pid {pid}")
    parts = line.split(None, 6)
    if len(parts) < 7:
        raise ValueError(f"unexpected ps output for pid {pid}: {line}")

    pid_s, rss, vsz, pcpu, pmem, etime, comm = parts
    blocks = {
        "metric:rss_kb": _sha(rss),
        "metric:vsz_kb": _sha(vsz),
        "metric:pcpu": _sha(pcpu),
        "metric:pmem": _sha(pmem),
        "metric:etime": _sha(etime),
        "metric:comm": _sha(comm),
    }
    return Snapshot(
        metadata={
            "mode": "ram",
            "platform": "darwin",
            "collector": "ps_fallback",
            "pid": int(pid_s),
            "region_count": len(blocks),
            "version": 1,
        },
        blocks=blocks,
    )


def _snapshot_self_runtime(pid: int) -> Snapshot:
    current_pid = os.getpid()
    if pid != current_pid:
        raise ValueError(
            f"permission-restricted environment: can only snapshot current pid ({current_pid}), requested {pid}"
        )

    if not tracemalloc.is_tracing():
        tracemalloc.start()
    current, peak = tracemalloc.get_traced_memory()
    usage = resource.getrusage(resource.RUSAGE_SELF)

    metrics = {
        "py_current_bytes": str(current),
        "py_peak_bytes": str(peak),
        "ru_maxrss": str(usage.ru_maxrss),
        "ru_minflt": str(usage.ru_minflt),
        "ru_majflt": str(usage.ru_majflt),
        "ru_nvcsw": str(usage.ru_nvcsw),
        "ru_nivcsw": str(usage.ru_nivcsw),
    }
    blocks = {f"metric:{k}": _sha(v) for k, v in metrics.items()}
    return Snapshot(
        metadata={
            "mode": "ram",
            "platform": platform.system().lower(),
            "collector": "python_runtime_self",
            "pid": pid,
            "region_count": len(blocks),
            "version": 1,
        },
        blocks=blocks,
    )


def create_ram_snapshot(cfg: RamSnapshotConfig) -> Snapshot:
    cfg.validate()
    system = platform.system().lower()
    if system == "linux":
        return _snapshot_linux(cfg.pid, cfg.max_regions)
    if system == "darwin":
        return _snapshot_macos(cfg.pid, cfg.max_regions)
    raise ValueError(f"unsupported platform for RAM snapshot: {system}")


def default_pid() -> int:
    return os.getpid()
