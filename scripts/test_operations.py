import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import operations as ops


class OperationsTests(unittest.TestCase):
    def test_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ops.FILES:
                (root / name).write_bytes(b"data")
            (root / "manifest.json").write_text(json.dumps(ops.hashes(root)))
            ops.verify(root)
            (root / "storage.tar").write_bytes(b"incomplete")
            with self.assertRaises(ValueError):
                ops.verify(root)

    def test_thresholds(self):
        stats = [dict(Name="db", CPUPerc="91%", MemPerc="90%")]
        self.assertEqual(
            ops.alerts(stats, False, 10, 120000),
            ["unhealthy", "low_disk", "stale_backup", "db:CPUPerc", "db:MemPerc"],
        )
        self.assertEqual(ops.alerts([], True, 2**31, 60), [])

    @patch("operations.status", return_value=["starting"])
    @patch("operations.docker")
    def test_stopped(self, docker, _status):
        with self.assertRaises(RuntimeError):
            ops.backup(Path("."))
        docker.assert_not_called()

    @patch("operations.shutil.disk_usage")
    @patch("operations.status", return_value=["healthy"] * 3)
    @patch("operations.docker", side_effect=[b"image", b"", RuntimeError("dump"), b""])
    def test_restart_on_failure(self, docker, _status, usage):
        usage.return_value.free = 2**32
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "dump"):
                ops.backup(Path(directory))
            docker.assert_called_with("start", ops.API)
            self.assertFalse(list(Path(directory).glob("backup-*")))
