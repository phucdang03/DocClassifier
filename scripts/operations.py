"""Local Docker Desktop operations for DocClassifier. No network notifications."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from datetime import datetime
from http.client import HTTPConnection
from pathlib import Path

NAMES = ["docclassify-production-" + role + "-1" for role in ("db", "backend", "frontend")]
DB, API, UI = NAMES
FILES = ("database.dump", "storage.tar")


def docker(*args, **kwargs):
    return subprocess.run(
        ["docker", *args],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=True,
        stdout=kwargs.pop("stdout", subprocess.PIPE),
        **kwargs,
    ).stdout


def hashes(path):
    result = {}
    for name in FILES:
        with (path / name).open("rb") as stream:
            result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def verify(path):
    if hashes(path) != json.loads((path / "manifest.json").read_text()):
        raise ValueError("Backup checksum mismatch")


def status():
    return (
        docker("inspect", "--format", "{{.State.Health.Status}}", *NAMES, timeout=15)
        .decode()
        .splitlines()
    )


def published_port(container=UI):
    # The scheduled copy runs outside the checkout. Docker knows the effective
    # binding, including shell overrides and ports changed since installation.
    raw = docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", container, timeout=15)
    mappings = json.loads(raw) or {}
    bindings = mappings.get("8080/tcp") or []
    if len(bindings) != 1 or bindings[0].get("HostIp") != "127.0.0.1":
        raise ValueError("Expected a single IPv4 loopback binding for frontend 8080/tcp")
    port = int(bindings[0].get("HostPort") or 0)
    if not 1 <= port <= 65535:
        raise ValueError("Invalid published port")
    return port


def ready(port):
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/ready")
        response = conn.getresponse()
        return response.status == 200 and json.loads(response.read(4096)) == {"status": "ready"}
    finally:
        conn.close()


def backup(root):
    if status() != ["healthy"] * 3:
        raise RuntimeError("Unhealthy stack")
    if shutil.disk_usage(root).free < 2**30:
        raise RuntimeError("Insufficient free space")
    image = docker("inspect", "--format", "{{.Image}}", API).decode().strip()
    work = Path(tempfile.mkdtemp(prefix="partial-", dir=root))
    dump = work / FILES[0]
    storage = work / FILES[1]
    try:
        docker("stop", "-t", "60", API)
        with dump.open("xb") as f:
            docker("exec", DB, "pg_dump", "-U", "docclassify", "-Fc", "docclassify", stdout=f)
        with storage.open("xb") as f:
            docker(
                "run",
                "--rm",
                "--network",
                "none",
                "--volumes-from",
                API + ":ro",
                image,
                "tar",
                "-C",
                "/app/storage",
                "-cf",
                "-",
                ".",
                stdout=f,
            )
    finally:
        docker("start", API)
    with dump.open("rb") as f:
        docker("exec", "-i", DB, "pg_restore", "-l", stdin=f, stdout=subprocess.DEVNULL)
    with tarfile.open(storage) as archive:
        archive.getmembers()
    (work / "manifest.json").write_text(json.dumps(hashes(work)), encoding="ascii")
    verify(work)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return work.rename(root / f"backup-{stamp}-{work.name[8:]}")


def alerts(stats, healthy, free, age):
    issues = []
    if not healthy:
        issues.append("unhealthy")
    if free < 2**30:
        issues.append("low_disk")
    if age > 30 * 3600:
        issues.append("stale_backup")
    for row in stats:
        for key in ("CPUPerc", "MemPerc"):
            if float(row[key].rstrip("%")) >= 90:
                issues.append(row["Name"] + ":" + key)
    return issues


def monitor(root):
    raw = docker("stats", "--no-stream", "--format", "{{json .}}", *NAMES, timeout=30)
    stats = [json.loads(line) for line in raw.splitlines()]
    port = published_port()
    healthy = len(stats) == 3 and status() == ["healthy"] * 3 and ready(port)
    disks = {"backup": shutil.disk_usage(root).free}
    if healthy:
        for container, mount in ((DB, "/var/lib/postgresql/data"), (API, "/app/storage")):
            line = docker("exec", container, "df", "-Pk", mount, timeout=10).splitlines()[-1]
            disks[container] = int(line.split()[3]) * 1024
    free = min(disks.values())
    latest = max((p.stat().st_mtime for p in root.glob("backup-*/manifest.json")), default=0)
    age = int(time.time() - latest)
    return dict(
        frontend_port=port,
        stats=stats,
        free_bytes=disks,
        backup_age_seconds=age,
        alerts=alerts(stats, healthy, free, age),
    )


def log(root, name, record):
    with (root / name).open("a", encoding="utf8") as f:
        f.write(json.dumps(record) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["backup", "monitor"])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--scheduled", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        folder = Path(os.environ["LOCALAPPDATA"]) / "Programs/DockerDesktop/resources/bin"
        os.environ["PATH"] = str(folder) + os.pathsep + os.environ["PATH"]
    if args.scheduled:
        try:
            docker("info", "--format", "{{.ServerVersion}}", timeout=15, stderr=subprocess.DEVNULL)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return
    record = dict(time=datetime.now().astimezone().isoformat(), action=args.action, alerts=[])
    try:
        if args.action == "backup":
            record["path"] = str(backup(root))
        else:
            record.update(monitor(root))
    except Exception as exc:
        record["alerts"] = [args.action + "_failed:" + type(exc).__name__]
        raise
    finally:
        log(root, "operations.jsonl", record)
        if record["alerts"]:
            log(root, "alerts.jsonl", record)
        print(json.dumps(record))
    if record["alerts"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
