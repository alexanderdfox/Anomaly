import unittest

from security_automata_app.disk_integrity import Snapshot, compare_snapshots
from security_automata_app.ram_integrity import RamSnapshotConfig, create_ram_snapshot, default_pid


class RamIntegrityTests(unittest.TestCase):
    def test_ram_snapshot_current_process(self) -> None:
        cfg = RamSnapshotConfig(pid=default_pid(), max_regions=200)
        snapshot = create_ram_snapshot(cfg)
        self.assertIn("mode", snapshot.metadata)
        self.assertEqual(snapshot.metadata["mode"], "ram")
        self.assertGreater(len(snapshot.blocks), 0)

    def test_compare_snapshot_detects_change(self) -> None:
        s1 = Snapshot(metadata={"mode": "ram"}, blocks={"a": "1"})
        s2 = Snapshot(metadata={"mode": "ram"}, blocks={"a": "2", "b": "3"})
        diffs = compare_snapshots(s1, s2)
        self.assertEqual(len(diffs), 2)


if __name__ == "__main__":
    unittest.main()
