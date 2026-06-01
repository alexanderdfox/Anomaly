from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def ensure_runs_dir(base_dir: Path | None = None) -> Path:
    root = base_dir or Path("runs")
    root.mkdir(parents=True, exist_ok=True)
    return root


def write_run_report(report: dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def default_run_path(base_dir: Path | None = None) -> Path:
    run_dir = ensure_runs_dir(base_dir)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return run_dir / f"run_{stamp}.json"


def load_json_file(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object in {path}")
    return data
