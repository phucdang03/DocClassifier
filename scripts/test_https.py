import unittest
from pathlib import Path
from unittest.mock import patch

import server
from check_https import check, validate_domain


class ServerTests(unittest.TestCase):
    def test_domains(self):
        for name in ["localhost", "docs.example.org", "v2-app.example.vn"]:
            self.assertEqual(validate_domain(name), name)

    def test_unsafe_input(self):
        for name in ["*", "127.0.0.1", "https://a.vn", "a.vn:80", "a.vn\n{}", "-a.vn", "a..vn"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_domain(name)

    def test_public_trust(self):
        with self.assertRaises(ValueError):
            check("docs.example.org", "local.crt")

    def test_backup_location(self):
        for path in [Path("."), server.ROOT / "unsafe"]:
            with self.assertRaises(ValueError):
                server.backup(path)

    @patch("server.subprocess.check_output", return_value="db\n")
    @patch("server.dc")
    def test_stopped_backend(self, dc, _ps):
        with self.assertRaises(RuntimeError):
            server.backup(server.ROOT.parent)
        dc.assert_not_called()
