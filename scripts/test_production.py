import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_production import validate
from init_production import initialize


class ProductionTests(unittest.TestCase):
    def test_init_once(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertTrue(initialize(root))
            p = root / ".env.production"
            initial = p.read_bytes()
            self.assertFalse(initialize(root))
            self.assertTrue(initial == p.read_bytes())
            pairs = dict(line.split("=", 1) for line in p.read_text().splitlines())
            self.assertTrue(len(pairs["DC_SECRET_KEY"]) == 64)
            self.assertTrue(len(pairs["DC_DB_PASSWORD"]) == 48)
            self.assertFalse((root / ".env").exists())

    def setUp(self):
        self.cfg = {
            svc: {"healthcheck": {"test": ["CMD", "check"]}, "read_only": True, "cap_drop": ["ALL"]}
            for svc in ["db", "frontend", "backend"]
        }
        self.cfg["db"]["environment"] = {"POSTGRES_PASSWORD": "x" * 48}
        self.cfg["backend"]["environment"] = {"SECRET_KEY": "y" * 64}
        self.cfg["frontend"]["ports"] = [
            {"host_ip": "127.0.0.1", "published": "8080", "target": 8080}
        ]

    def test_ports(self):
        self.assertEqual(validate(self.cfg), 8080)
        for svc in ["db", "backend"]:
            self.cfg[svc]["ports"] = [{"target": 8000}]
            with self.assertRaises(RuntimeError):
                validate(self.cfg)
            self.cfg[svc].pop("ports")
        self.cfg["frontend"]["ports"][0]["host_ip"] = "0.0.0.0"
        with self.assertRaises(RuntimeError):
            validate(self.cfg)

    def test_forbid_host_bind(self):
        self.cfg["backend"]["volumes"] = [{"type": "bind"}]
        with self.assertRaises(RuntimeError):
            validate(self.cfg)

    def test_reused_password(self):
        self.cfg["backend"]["environment"]["SECRET_KEY"] = "x" * 48
        with self.assertRaises(RuntimeError):
            validate(self.cfg)
