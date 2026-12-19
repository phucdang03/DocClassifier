"""Check TLS with system trust or an explicit local CA, without following redirects."""

import argparse
import re
import ssl
from http.client import HTTPConnection, HTTPSConnection


def validate_domain(host):
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if host != "localhost" and (
        len(host) > 253 or not re.fullmatch(rf"(?:{label}\.)+[a-z]{{2,63}}", host)
    ):
        raise ValueError("Expected a lowercase DNS name without scheme, path or port")
    return host


def check(host, ca=None):
    validate_domain(host)
    if ca and host != "localhost":
        raise ValueError("Public deployments must use system trust")
    context = ssl.create_default_context(cafile=ca)
    conn = HTTPConnection(host, timeout=10)
    try:
        conn.request("GET", "/ready?probe=1")
        response = conn.getresponse()
        if (
            response.status != 308
            or response.getheader("Location") != f"https://{host}/ready?probe=1"
        ):
            raise RuntimeError("Expected same-host HTTP to HTTPS redirect")
        print("PASS HTTP 308 and query preservation")
    finally:
        conn.close()
    for path, status in [
        ("/", 200),
        ("/health", 200),
        ("/ready", 200),
        ("/api/auth/me", 401),
        ("/docs", 404),
        ("/openapi.json", 404),
        ("/.env", 404),
    ]:
        conn = HTTPSConnection(host, timeout=10, context=context)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            if response.status != status:
                raise RuntimeError(f"{path} expected {status}, received {response.status}")
            if not response.getheader("Strict-Transport-Security"):
                raise RuntimeError("Missing HSTS")
            if path == "/" and b"<html" not in response.read(8192).lower():
                raise RuntimeError("Missing HTML")
            print(f"PASS HTTPS {path} {status} HSTS")
        finally:
            conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("host", type=validate_domain)
    parser.add_argument("--ca", help="Local test root certificate")
    args = parser.parse_args()
    check(args.host, args.ca)
