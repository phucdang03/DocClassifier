"""Exercise the local HTTPS overlay after check_edge in disposable CI only."""

import json
import os
import secrets
import ssl
import subprocess
import tempfile
from http.client import HTTPSConnection
from pathlib import Path

from acceptance import probe, require


def main():
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("COMPOSE_PROJECT_NAME") != "docclassifier-ci"
    ):
        raise ValueError("Requires an isolated GitHub Actions runner")
    cmd = [
        "docker",
        "compose",
        "--env-file",
        ".env.production",
        "-f",
        "compose.production.yml",
        "-f",
        "compose.https.yml",
    ]
    env = dict(os.environ, DC_DOMAIN="localhost", DC_BIND="127.0.0.1")
    subprocess.run(
        [*cmd, "up", "--no-build", "-d", "--wait", "--wait-timeout", "120"], env=env, check=True
    )
    with tempfile.TemporaryDirectory() as work:
        ca = Path(work) / "root.crt"
        ca.write_bytes(
            subprocess.check_output(
                [
                    *cmd,
                    "exec",
                    "-T",
                    "gateway",
                    "cat",
                    "/data/caddy/pki/authorities/local/root.crt",
                ],
                env=env,
            )
        )
        email = secrets.token_hex(10) + "@example.org"
        password = secrets.token_hex(18)
        conn = HTTPSConnection(
            "localhost", context=ssl.create_default_context(cafile=ca), timeout=10
        )
        try:
            conn.request(
                "POST",
                "/api/auth/register",
                json.dumps(dict(email=email, password=password)),
                {"Content-Type": "application/json"},
            )
            require(conn.getresponse().status == 201, "Test account setup failed")
        finally:
            conn.close()
        print(json.dumps(probe("localhost", ca, email, password, 5, 20)))


if __name__ == "__main__":
    main()
