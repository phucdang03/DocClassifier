"""Read-only checks for the production Compose project. Never echo resolved secrets."""

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
CMD = ["docker", "compose", "--env-file", ".env.production", "-f", "compose.production.yml"]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def compose(*args):
    p = subprocess.run(
        [*CMD, *args], cwd=ROOT, capture_output=True, text=True, timeout=45, check=False
    )
    require(p.returncode == 0, f"Compose failed at {args[0]}. Check Docker and .env.production.")
    return p.stdout


def validate(services):
    db, api, web = [services[k] for k in ("db", "backend", "frontend")]
    require(not db.get("ports") and not api.get("ports"), "Unexpected database or API port")
    ports = web["ports"]
    require(
        len(ports) == 1 and ports[0]["host_ip"] == "127.0.0.1" and ports[0]["target"] == 8080,
        "Expected only a loopback web port",
    )
    for service in (web, api, db):
        require(
            all(v["type"] == "volume" for v in service.get("volumes", [])), "Unexpected host mount"
        )
        require(service.get("healthcheck", {}).get("test"), "Missing healthcheck")
    for service in (web, api):
        require(
            service.get("read_only") and "ALL" in service.get("cap_drop", []),
            "Expected read-only service with all capabilities dropped",
        )
    password = db["environment"]["POSTGRES_PASSWORD"]
    secret = api["environment"]["SECRET_KEY"]
    require(
        re.fullmatch(r"[A-Za-z0-9_-]{32,}", password)
        and len(secret) >= 32
        and secret != password
        and secret != "replace_with_a_long_random_string",
        "Use independent generated credentials",
    )
    return int(ports[0]["published"])


def verify_http(port):
    opener = build_opener(ProxyHandler({}))

    def get(path, expected=200):
        try:
            with opener.open(f"http://127.0.0.1:{port}{path}", timeout=10) as response:
                require(response.status == expected, f"Unexpected response for {path}")
                return response.read(), response.headers
        except HTTPError as exc:
            require(exc.code == expected, f"{path} returned {exc.code}")
            exc.close()
            return b"", {}

    for path, status in (("/health", "ok"), ("/ready", "ready")):
        require(json.loads(get(path)[0])["status"] == status, path)
    page, headers = get("/")
    asset = re.search(rb'src="(/assets/[^"]+\.js)"', page)
    require(
        asset and b"/@vite" not in page and headers["Cache-Control"] == "no-store",
        "Missing production HTML",
    )
    body, static_headers = get(asset.group(1).decode())
    require(body and "immutable" in static_headers.get("Cache-Control", ""), "Missing asset cache")
    assets = compose("exec", "-T", "frontend", "ls", "/srv/ui/assets").splitlines()
    worker = next((n for n in assets if re.fullmatch(r"pdf\.worker[^/]*\.mjs", n)), None)
    require(worker, "Missing bundled PDF.js worker")
    code, headers = get("/assets/" + worker)
    require(code and "javascript" in headers["Content-Type"], "Invalid worker MIME type")
    get("/api/auth/me", 401)
    for path in ("/docs", "/openapi.json", "/assets/missing.js", "/.env"):
        get(path, 404)


def main():
    port = validate(json.loads(compose("config", "--format", "json"))["services"])
    print("PASS production settings, volumes and ports")
    if "--running" in sys.argv:
        require(
            "0019 (head)" in compose("exec", "-T", "backend", "alembic", "current"),
            "Check schema version",
        )
        for svc in ("backend", "frontend"):
            require(
                int(compose("exec", "-T", svc, "id", "-u").strip()) > 0, "Unexpected root process"
            )
        verify_http(port)
        print("PASS migration, non-root users, readiness, compiled assets, proxy and blocked paths")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError) as err:
        sys.exit(str(err) if type(err) is RuntimeError else type(err).__name__)
