"""Exercise the test-only static location from two separate Compose clients."""

import json
import os
import subprocess
from pathlib import Path

from operations import published_port, ready

ROOT = Path(__file__).resolve().parents[1]
CLIENT = """
import json, ssl, sys
from http.client import HTTPConnection

ctx = ssl.create_default_context(cadata=sys.stdin.read())
headers = {"Host":"localhost","X-Real-IP":"192.0.2.45","X-Forwarded-For":"192.0.2.46"}
out = {}
for host,port in [("frontend",8080),("gateway",443)]:
    conn=HTTPConnection(host,port,timeout=8)
    conn.connect()
    source=conn.sock.getsockname()[0]
    if host=="gateway":
        conn.sock=ctx.wrap_socket(conn.sock,server_hostname="localhost")
    conn.request("GET","/edge-check",headers=headers)
    response=conn.getresponse()
    if response.status != 200 or response.getheader("X-Probe-Address")!=source:
        raise RuntimeError(f"Client address mismatch or unexpected response via {host} ({response.status})")
    out[host]=source
    conn.close()
print(json.dumps(out))
"""


def check():
    project = os.environ["COMPOSE_PROJECT_NAME"]
    if not project.startswith(("docclassifier-ci", "docclassifier-lab")):
        raise ValueError("Use only a disposable CI or lab stack")
    port = published_port(project + "-frontend-1")
    if port != int(os.environ["DC_PORT"]) or not ready(port):
        raise RuntimeError("Unexpected published port or readiness response")
    print("PASS published port", port, flush=True)
    cmd = [
        "docker",
        "compose",
        "--env-file",
        ".env.production",
        "-f",
        "compose.production.yml",
        "-f",
        "compose.https.yml",
        "-f",
        "compose.edge-test.yml",
    ]

    def dc(*args, data=None):
        return subprocess.check_output([*cmd, *args], cwd=ROOT, input=data, timeout=150)

    dc("up", "--no-build", "-d", "--wait", "--wait-timeout", "120")
    ca = dc("exec", "-T", "gateway", "cat", "/data/caddy/pki/authorities/local/root.crt")
    clients = []
    for mode in [("exec", "-T"), ("run", "--rm", "--no-deps", "-T")]:
        clients.append(json.loads(dc(*mode, "backend", "python", "-c", CLIENT, data=ca)))
    if clients[0]["gateway"] == clients[1]["gateway"]:
        raise RuntimeError("Test clients must have distinct addresses")
    print("PASS distinct clients over Caddy TLS and direct TCP, untrusted headers ignored")


if __name__ == "__main__":
    check()
