"""TC18.1. Bounded read load and one disposable User session. No redirects."""

import argparse
import json
import math
import os
import socket
import ssl
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from http.client import HTTPSConnection
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode

from check_https import check, validate_domain


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def measure(probe, workers, rounds):
    def call(_):
        start = time.perf_counter()
        probe()
        return (time.perf_counter() - start) * 1000

    with ThreadPoolExecutor(workers) as pool:
        times = sorted(pool.map(call, range(workers * rounds)))
    return dict(
        concurrency=workers,
        requests=len(times),
        p95_ms=round(times[math.ceil(0.95 * len(times)) - 1], 2),
    )


def refresh_cookie(headers, sid):
    cookies = SimpleCookie()
    cookies.load(headers.get("Set-Cookie", ""))
    item = cookies.get("dc_refresh_" + sid)
    require(
        item
        and item["secure"]
        and item["httponly"]
        and item["samesite"].lower() == "strict"
        and item["path"] == "/api/auth/refresh"
        and item.value,
        "Unsafe refresh cookie",
    )
    return item.OutputString(attrs=[])


def probe(host, ca, email, password, workers, rounds):
    validate_domain(host)
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    with redirect_stdout(sys.stderr):
        check(host, ca)
    ctx = ssl.create_default_context(cafile=ca)

    def request(path, status=200, *, token=None, body=None, headers=None):
        headers = dict(headers or {})
        if token:
            headers["Authorization"] = "Bearer " + token
        conn = HTTPSConnection(host, context=ctx, timeout=10)
        try:
            conn.request("GET" if body is None else "POST", path, body, headers)
            res = conn.getresponse()
            require(res.status == status, f"{path} expected {status}, received {res.status}")
            raw = res.read()
            return (json.loads(raw) if raw else None), res.headers
        finally:
            conn.close()

    def ready():
        require(request("/ready")[0] == {"status": "ready"}, "Readiness failed")

    ready()
    require(request("/health")[0] == {"status": "ok"}, "Health failed")
    auth, headers = request(
        "/api/auth/login",
        body=urlencode(dict(username=email, password=password)),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    sid = auth["session_id"]
    token = auth["access_token"]
    try:
        cookie = refresh_cookie(headers, sid)
        user = request("/api/auth/me", token=token)[0]
        require(
            user["role"] == "user" and user["email"] == email.lower(), "Expected dedicated User"
        )
        request("/api/auth/users", 403, token=token)
        renewed, h = request(
            "/api/auth/refresh", body=b"", headers={"X-Doc-Session": sid, "Cookie": cookie}
        )
        token = renewed["access_token"]
        require(
            renewed["session_id"] == sid and refresh_cookie(h, sid) != cookie,
            "Session did not rotate",
        )
        require(request("/api/auth/me", token=token)[0]["id"] == user["id"], "Identity changed")

        def library():
            data = request("/api/documents?limit=1", token=token)[0]
            require(isinstance(data["items"], list), "Invalid library response")

        loads = {
            name: measure(fn, workers, rounds)
            for name, fn in [("ready", ready), ("library", library)]
        }
    finally:
        request("/api/auth/logout", 204, body=b"", token=token)
    request("/api/auth/me", 401, token=token)
    return dict(
        host=host,
        scope="local" if host == "localhost" else "target",
        dns_records=len(addresses),
        https=True,
        health="ok",
        ready="ready",
        user_denied_admin=True,
        session_revoked=True,
        load=loads,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("host", type=validate_domain)
    parser.add_argument("--ca", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 6), default=2)
    parser.add_argument("--rounds", type=int, choices=range(1, 21), default=10)
    args = parser.parse_args()
    print(
        json.dumps(
            probe(
                args.host,
                args.ca,
                os.environ["DC_TEST_EMAIL"],
                os.environ["DC_TEST_PASSWORD"],
                args.workers,
                args.rounds,
            )
        )
    )
