"""Validate DocClassifier development Compose without printing secrets."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def output(cmd):
    result = subprocess.run(cmd, check=False, cwd=ROOT, text=True, capture_output=True, timeout=60)
    require(result.returncode == 0, "Command failed: " + " ".join(cmd))
    return result.stdout


def validate(services):
    for name, port in (("db", 5432), ("backend", 8000), ("frontend", 5173)):
        svc = services[name]
        require(svc["healthcheck"]["test"], f"Missing healthcheck for {name}")
        ports = svc["ports"]
        require(
            len(ports) == 1
            and ports[0].get("host_ip") == "127.0.0.1"
            and int(ports[0]["published"]) == ports[0]["target"] == port,
            f"Unexpected binding for {name}",
        )
    db = services["db"]["environment"]
    api = services["backend"]["environment"]
    url = urlsplit(api["DATABASE_URL"])
    require(
        url.scheme == "postgresql+psycopg"
        and url.hostname == "db"
        and url.port in (None, 5432)
        and unquote(url.username or "") == db["POSTGRES_USER"]
        and unquote(url.password or "") == db["POSTGRES_PASSWORD"]
        and unquote(url.path) == "/" + db["POSTGRES_DB"],
        "DATABASE_URL does not match db",
    )
    require(db["POSTGRES_PASSWORD"] != "change_me", "Replace the example password")
    secret = api.get("SECRET_KEY", "")
    require(
        len(secret) >= 32 and secret != "replace_with_a_long_random_string",
        "Check SECRET_KEY",
    )
    require(
        services["frontend"]["environment"]["DOC_API_PROXY"] == "http://backend:8000",
        "Unexpected frontend proxy",
    )


def smoke(cmd):
    require(
        "0018 (head)" in output(cmd + ["exec", "-T", "backend", "alembic", "current"]),
        "Expected Alembic 0018",
    )
    opener = build_opener(ProxyHandler({}))
    for path, status in (("health", "ok"), ("ready", "ready")):
        with opener.open("http://127.0.0.1:8000/" + path, timeout=8) as r:
            require(json.load(r)["status"] == status, path)
    with opener.open("http://127.0.0.1:5173/", timeout=8) as r:
        require(b'id="root"' in r.read(), "Missing dashboard root")
    try:
        opener.open("http://127.0.0.1:5173/api/auth/me", timeout=8).close()
    except HTTPError as e:
        require(e.code == 401, "Unexpected API proxy response")
    else:
        raise ValueError("Anonymous /api/auth/me did not return 401")
    print("PASS migration, health, readiness, dashboard and API proxy")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--running", action="store_true")
    parser.add_argument("--compose", help="Optional standalone Compose executable path")
    args = parser.parse_args()
    cmd = [args.compose] if args.compose else ["docker", "compose"]
    try:
        require(shutil.which(cmd[0]), "Compose executable unavailable")
        validate(json.loads(output(cmd + ["config", "--format", "json"]))["services"])
        output(cmd + ["-f", "compose.integration.yml", "config", "--quiet"])
        print("PASS Compose configuration, bindings, credentials and proxy settings")
        if args.running:
            smoke(cmd)
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc) if type(exc) is ValueError else type(exc).__name__)
