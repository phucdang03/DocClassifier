"""Read rendered Compose JSON on stdin without logging credentials."""

import json
import sys


def check(config):
    services = config["services"]
    exposed = [
        (name, p["host_ip"], str(p["published"]), p["target"])
        for name, s in services.items()
        for p in s.get("ports", [])
    ]
    if exposed != [("gateway", "127.0.0.1", "8443", 443)]:
        raise ValueError("Unexpected lab port")
    if not config["networks"]["default"]["internal"]:
        raise ValueError("Expected internal network")
    for name in ("db", "frontend"):
        if set(services[name]["networks"]) != {"default"}:
            raise ValueError("Unexpected egress")
    api = services["backend"]
    if api["build"]["target"] != "aws" or "app.scripts.verify_originals" not in " ".join(
        api["command"]
    ):
        raise ValueError("Missing preflight")
    env = api["environment"]
    if env["ORIGINAL_STORE"] not in {"disk", "s3"} or any(k.startswith("AWS_") for k in env):
        raise ValueError("Invalid storage configuration")
    print("PASS TC25 localhost:8443, private DB, storage preflight", env["ORIGINAL_STORE"])


if __name__ == "__main__":
    check(json.load(sys.stdin))
