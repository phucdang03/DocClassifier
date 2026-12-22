"""Restore a trusted local snapshot into fresh volumes and measure loopback only."""

import argparse
import json
import math
import secrets
import statistics
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode

from init_production import initialize
from operations import docker, verify

ROOT = Path(__file__).resolve().parents[1]
PORT = 8105
CHECK = """
import hashlib,json
from sqlalchemy import select
from app.core.database import SessionLocal
from app.core.config import settings
from app.models import Document, ModelVersion, LabelSet
from app.services.model_loader import load_active
with SessionLocal() as db:
    count=0
    for doc in db.scalars(select(Document)):
        with (settings.storage_dir/doc.storage_path).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=doc.content_hash:
                raise ValueError("Document mismatch")
        count+=1
    active=list(db.scalars(select(ModelVersion).where(ModelVersion.status=="active")))
    for model in active:
        load_active(db,model.label_set_id)
    sid=db.scalar(select(LabelSet.id).where(LabelSet.name=="DEMO · Tiếng Việt 10.4",LabelSet.owner_id.is_(None)))
    if not sid or not any(m.label_set_id==sid for m in active):
        raise ValueError("Missing DEMO")
    print(json.dumps(dict(documents=count,active_models=len(active),sid=sid)))
"""


def request(path, data=None, token=None):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    elif data:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    conn = HTTPConnection("127.0.0.1", PORT, timeout=10)
    try:
        conn.request("POST" if data else "GET", path, data, headers)
        response = conn.getresponse()
        if response.status not in (200, 201):
            raise RuntimeError(response.status)
        return json.loads(response.read())
    finally:
        conn.close()


def account():
    email = secrets.token_hex(12) + "@example.com"
    password = secrets.token_hex(16)
    request("/api/auth/register", dict(email=email, password=password))
    return request("/api/auth/login", urlencode(dict(username=email, password=password)))[
        "access_token"
    ]


def measure(tokens, sid, preview):
    def worker(token):
        times = []
        errors = 0
        for _ in range(20):
            begin = time.perf_counter()
            try:
                if preview:
                    response = request(
                        "/api/predictions/preview",
                        dict(label_set_id=sid, text="Sao lưu cơ sở dữ liệu trên máy chủ"),
                        token,
                    )
                    if "Công nghệ" not in [r["name"] for r in response["scores"] if r["selected"]]:
                        raise ValueError("Wrong prediction")
                else:
                    request("/ready")
            except Exception:
                errors += 1
            times.append((time.perf_counter() - begin) * 1000)
        return times, errors

    start = time.perf_counter()
    with ThreadPoolExecutor(len(tokens)) as pool:
        rows = list(pool.map(worker, tokens))
    elapsed = time.perf_counter() - start
    times = sorted(t for batch, _ in rows for t in batch)
    return dict(
        endpoint="preview" if preview else "ready",
        users=len(tokens),
        requests=len(times),
        errors=sum(e for _, e in rows),
        rps=round(len(times) / elapsed, 2),
        median_ms=round(statistics.median(times), 2),
        p95_ms=round(times[math.ceil(0.95 * len(times)) - 1], 2),
    )


def drill(snapshot):
    verify(snapshot)
    project = "docclassifier-drill-" + secrets.token_hex(8)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        initialize(work)
        override = work / "lab.yml"
        override.write_text(
            """services:
  backend:
    image: docclassify-production-backend:latest
  frontend:
    image: docclassify-production-frontend:latest
    ports: !override
      - "127.0.0.1:8105:8080"
""",
            encoding="utf8",
        )

        def dc(*args, **kwargs):
            return docker(
                "compose",
                "-p",
                project,
                "--env-file",
                str(work / ".env.production"),
                "-f",
                str(ROOT / "compose.production.yml"),
                "-f",
                str(override),
                *args,
                cwd=ROOT,
                **kwargs,
            )

        started = time.monotonic()
        try:
            dc("up", "-d", "--wait", "--no-build", "--pull", "never", "db")
            with (snapshot / "database.dump").open("rb") as stream:
                dc(
                    "exec",
                    "-T",
                    "db",
                    "pg_restore",
                    "-U",
                    "docclassify",
                    "--exit-on-error",
                    "-d",
                    "docclassify",
                    stdin=stream,
                )
            with (snapshot / "storage.tar").open("rb") as stream:
                dc(
                    "run",
                    "--pull",
                    "never",
                    "--no-deps",
                    "--rm",
                    "-T",
                    "backend",
                    "tar",
                    "-xf",
                    "-",
                    "-C",
                    "/app/storage",
                    stdin=stream,
                )
            dc("up", "-d", "--wait", "--no-build", "--pull", "never")
            report = json.loads(dc("exec", "-T", "backend", "python", "-c", CHECK))
            report["restore_seconds"] = round(time.monotonic() - started, 2)
            print(json.dumps(report), flush=True)
            tokens = [account() for _ in range(10)]
            for n in (1, 5, 10):
                for preview in (False, True):
                    result = measure(tokens[:n], report["sid"], preview)
                    print(json.dumps(result), flush=True)
                    if result["errors"]:
                        raise RuntimeError("Load check failed")
        finally:
            dc("down", "-v")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    drill(parser.parse_args().snapshot)
