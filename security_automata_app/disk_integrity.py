from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import Ant, AnomalyEvent


@dataclass
class DiskSnapshotConfig:
    root: Path
    block_size: int = 4096
    max_files: int = 2000
    include_hidden: bool = False

    def validate(self) -> None:
        if not self.root.exists() or not self.root.is_dir():
            raise ValueError(f"root path does not exist or is not a directory: {self.root}")
        if self.block_size < 512:
            raise ValueError("block_size must be >= 512")
        if self.max_files < 1:
            raise ValueError("max_files must be >= 1")


@dataclass
class Snapshot:
    metadata: dict[str, Any]
    blocks: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return {"metadata": self.metadata, "blocks": self.blocks}


@dataclass
class FileDiff:
    key: str
    kind: str  # added|removed|modified
    old_digest: str | None
    new_digest: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "kind": self.kind,
            "old_digest": self.old_digest,
            "new_digest": self.new_digest,
        }


def _iter_files(root: Path, include_hidden: bool) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if not include_hidden and any(part.startswith(".") for part in rel.parts):
            continue
        files.append(path)
    files.sort(key=lambda p: str(p))
    return files


def _hash_block(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_snapshot(cfg: DiskSnapshotConfig) -> Snapshot:
    cfg.validate()
    blocks: dict[str, str] = {}
    files = _iter_files(cfg.root, cfg.include_hidden)[: cfg.max_files]

    for path in files:
        rel = path.relative_to(cfg.root).as_posix()
        with path.open("rb") as f:
            block_index = 0
            while True:
                chunk = f.read(cfg.block_size)
                if not chunk:
                    break
                key = f"{rel}:{block_index}"
                blocks[key] = _hash_block(chunk)
                block_index += 1

            if block_index == 0:
                # Preserve empty files in baseline.
                key = f"{rel}:0"
                blocks[key] = _hash_block(b"")

    metadata = {
        "root": str(cfg.root.resolve()),
        "block_size": cfg.block_size,
        "max_files": cfg.max_files,
        "include_hidden": cfg.include_hidden,
        "file_count": len(files),
        "block_count": len(blocks),
        "version": 1,
    }
    return Snapshot(metadata=metadata, blocks=blocks)


def compare_snapshots(baseline: Snapshot, current: Snapshot) -> list[FileDiff]:
    diffs: list[FileDiff] = []
    all_keys = sorted(set(baseline.blocks) | set(current.blocks))
    for key in all_keys:
        old = baseline.blocks.get(key)
        new = current.blocks.get(key)
        if old is None and new is not None:
            diffs.append(FileDiff(key=key, kind="added", old_digest=None, new_digest=new))
        elif old is not None and new is None:
            diffs.append(FileDiff(key=key, kind="removed", old_digest=old, new_digest=None))
        elif old != new:
            diffs.append(FileDiff(key=key, kind="modified", old_digest=old, new_digest=new))
    return diffs


def write_snapshot(snapshot: Snapshot, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot.to_dict(), indent=2), encoding="utf-8")


def read_snapshot(path: Path) -> Snapshot:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("snapshot must be a JSON object")
    metadata = raw.get("metadata")
    blocks = raw.get("blocks")
    if not isinstance(metadata, dict) or not isinstance(blocks, dict):
        raise ValueError("snapshot missing metadata or blocks")
    cleaned_blocks = {str(k): str(v) for k, v in blocks.items()}
    return Snapshot(metadata=metadata, blocks=cleaned_blocks)


def _grid_dimensions(cell_count: int, width: int) -> tuple[int, int]:
    height = max(1, (cell_count + width - 1) // width)
    return width, height


def _digest_bit(digest: str) -> int:
    # Use first hex nibble parity as the cell state.
    return int(digest[0], 16) & 1


def _initialize_ants(ant_count: int, width: int, height: int) -> list[Ant]:
    ants: list[Ant] = []
    for i in range(1, ant_count + 1):
        ants.append(Ant(x=(i * 4) % width, y=(i * 3) % height, facing=0))
    return ants


def _move_forward(ant: Ant, width: int, height: int) -> None:
    if ant.facing == 0:
        ant.y = (ant.y - 1) % height
    elif ant.facing == 1:
        ant.x = (ant.x + 1) % width
    elif ant.facing == 2:
        ant.y = (ant.y + 1) % height
    else:
        ant.x = (ant.x - 1) % width


def ant_inspect_snapshot(
    baseline: Snapshot,
    current: Snapshot,
    ant_count: int = 4,
    scan_steps: int = 200,
    width: int = 64,
) -> list[AnomalyEvent]:
    if ant_count < 1 or scan_steps < 1 or width < 2:
        raise ValueError("ant_count >=1, scan_steps >=1, width >=2 are required")

    keys = sorted(set(baseline.blocks) | set(current.blocks))
    if not keys:
        return []

    width, height = _grid_dimensions(len(keys), width=width)
    expected = [[0 for _ in range(width)] for _ in range(height)]
    actual = [[0 for _ in range(width)] for _ in range(height)]
    key_at_cell: dict[tuple[int, int], str] = {}
    trail = [[False for _ in range(width)] for _ in range(height)]

    for idx, key in enumerate(keys):
        y = idx // width
        x = idx % width
        key_at_cell[(x, y)] = key
        old = baseline.blocks.get(key)
        new = current.blocks.get(key)
        expected[y][x] = _digest_bit(old) if old else 0
        actual[y][x] = _digest_bit(new) if new else 0

    ants = _initialize_ants(ant_count, width, height)
    events: list[AnomalyEvent] = []
    seen_cells: set[tuple[int, int]] = set()

    for step in range(1, scan_steps + 1):
        for ant_id, ant in enumerate(ants, start=1):
            observed = actual[ant.y][ant.x]
            wanted = expected[ant.y][ant.x]
            if observed != wanted:
                marker = (ant.x, ant.y)
                if marker not in seen_cells:
                    events.append(
                        AnomalyEvent(
                            step=step,
                            ant_id=ant_id,
                            x=ant.x,
                            y=ant.y,
                            observed=observed,
                            expected=wanted,
                        )
                    )
                    seen_cells.add(marker)

            ant.facing = (ant.facing + 1) % 4 if trail[ant.y][ant.x] else (ant.facing - 1) % 4
            trail[ant.y][ant.x] = not trail[ant.y][ant.x]
            _move_forward(ant, width=width, height=height)

    return events
