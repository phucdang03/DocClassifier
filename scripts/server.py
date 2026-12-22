"""Operate the isolated HTTPS Compose project from a trusted server checkout."""

import argparse
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

from check_https import validate_domain
from init_production import initialize
from operations import hashes, verify

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = [
    "docker",
    "compose",
    "-p",
    "docclassify-server",
    "--env-file",
    ".env.production",
    "-f",
    "compose.production.yml",
    "-f",
    "compose.https.yml",
]


def dc(*args, **kwargs):
    subprocess.run([*COMPOSE, *args], check=True, cwd=ROOT, **kwargs)


def backup(directory):
    # Pause writes across both stores. Never start a previously stopped deployment.
    if not directory.is_absolute() or directory.resolve().is_relative_to(ROOT):
        raise ValueError("Use an absolute backup directory outside the repository")
    running = subprocess.check_output(
        [*COMPOSE, "ps", "--status", "running", "--services"], cwd=ROOT, text=True
    )
    if "backend" not in running.splitlines():
        raise RuntimeError("Backend must be running before backup")
    target = Path(tempfile.mkdtemp(prefix="partial-", dir=directory))
    try:
        dc("stop", "backend")
        dump = target / "database.dump"
        with dump.open("xb") as stream:
            dc(
                "exec",
                "-T",
                "db",
                "pg_dump",
                "-U",
                "docclassify",
                "-Fc",
                "docclassify",
                stdout=stream,
            )
        with dump.open("rb") as stream:
            dc("exec", "-T", "db", "pg_restore", "-l", stdin=stream, stdout=subprocess.DEVNULL)
        archive = target / "storage.tar"
        with archive.open("xb") as stream:
            dc(
                "run",
                "--pull",
                "never",
                "--no-deps",
                "--rm",
                "-T",
                "backend",
                "tar",
                "-C",
                "/app/storage",
                "-cf",
                "-",
                ".",
                stdout=stream,
            )
        with tarfile.open(archive) as content:
            content.getmembers()
    finally:
        dc("start", "backend")
    (target / "manifest.json").write_text(json.dumps(hashes(target)), encoding="ascii")
    verify(target)
    print(target.rename(target.with_name(target.name.replace("partial-", "backup-", 1))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["up", "status", "backup", "stop"])
    parser.add_argument("--domain", type=validate_domain, default="localhost")
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    os.environ["DC_DOMAIN"] = args.domain
    os.environ["DC_BIND"] = "127.0.0.1" if args.domain == "localhost" else "0.0.0.0"
    if args.action == "up":
        initialize(ROOT)
        dc("config", "--quiet")
        dc("up", "--build", "--wait", "--wait-timeout", "180")
    elif args.action == "backup":
        if not args.directory:
            parser.error("backup requires --directory")
        backup(args.directory)
    else:
        dc("ps" if args.action == "status" else "stop")


if __name__ == "__main__":
    main()
