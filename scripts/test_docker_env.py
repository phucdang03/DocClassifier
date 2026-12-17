import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from check_docker import ROOT, validate
from init_env import initialize


class EnvironmentTests(unittest.TestCase):
    def test_create_once_and_match(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_bytes((ROOT / ".env.example").read_bytes())
            self.assertTrue(initialize(root))
            original = (root / ".env").read_bytes()
            self.assertFalse(initialize(root))
            self.assertTrue(original == (root / ".env").read_bytes())
            self.assertNotIn(b"change_me", original)
            self.assertNotIn(b"replace_with_a_long_random_string", original)

    def test_placeholder_drift(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text("SECRET_KEY=")
            with self.assertRaises(ValueError):
                initialize(root)
            self.assertFalse((root / ".env").exists())

    def test_bad_settings(self):
        services = {}
        for name, port in (("db", 5432), ("backend", 8000), ("frontend", 5173)):
            services[name] = dict(
                healthcheck={"test": ["CMD", "probe"]},
                ports=[dict(host_ip="127.0.0.1", published=str(port), target=port)],
            )
        services["db"]["environment"] = dict(
            POSTGRES_USER="a", POSTGRES_PASSWORD="fake", POSTGRES_DB="b"
        )
        services["backend"]["environment"] = dict(
            DATABASE_URL="postgresql+psycopg://a:fake@db:5432/b", SECRET_KEY="x" * 64
        )
        services["frontend"]["environment"] = dict(DOC_API_PROXY="http://backend:8000")
        validate(services)
        for name, key, value in [
            ("backend", "SECRET_KEY", "short"),
            ("frontend", "DOC_API_PROXY", "http://localhost"),
            ("db", "POSTGRES_PASSWORD", "mismatch"),
        ]:
            copy = deepcopy(services)
            copy[name]["environment"][key] = value
            with self.assertRaises(ValueError):
                validate(copy)
        services["db"]["ports"][0]["host_ip"] = "0.0.0.0"
        with self.assertRaises(ValueError):
            validate(services)
