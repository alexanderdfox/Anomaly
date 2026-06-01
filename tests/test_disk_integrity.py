import json
import tempfile
import unittest
from pathlib import Path

from security_automata_app.disk_integrity import (
    DiskSnapshotConfig,
    ant_inspect_snapshot,
    compare_snapshots,
    create_snapshot,
    read_snapshot,
    write_snapshot,
)


class DiskIntegrityTests(unittest.TestCase):
    def test_baseline_and_verify_detects_modification(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / "sample.bin"
            target.write_bytes(b"hello world")

            cfg = DiskSnapshotConfig(root=root, block_size=512, max_files=100, include_hidden=False)
            baseline = create_snapshot(cfg)

            target.write_bytes(b"hello xorld")
            current = create_snapshot(cfg)
            diffs = compare_snapshots(baseline, current)
            self.assertGreaterEqual(len(diffs), 1)
            self.assertTrue(any(d.kind == "modified" for d in diffs))

            ant_events = ant_inspect_snapshot(baseline, current, ant_count=2, scan_steps=100, width=8)
            self.assertGreaterEqual(len(ant_events), 1)

    def test_snapshot_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.txt").write_text("abc", encoding="utf-8")
            cfg = DiskSnapshotConfig(root=root)
            snapshot = create_snapshot(cfg)

            out = root / "snapshot.json"
            write_snapshot(snapshot, out)
            loaded = read_snapshot(out)
            self.assertEqual(snapshot.metadata["block_count"], loaded.metadata["block_count"])
            self.assertEqual(snapshot.blocks, loaded.blocks)

            # Basic JSON sanity.
            raw = json.loads(out.read_text(encoding="utf-8"))
            self.assertIn("metadata", raw)
            self.assertIn("blocks", raw)


if __name__ == "__main__":
    unittest.main()
