"""TC18.2. Two isolated PostgreSQL clusters, synthetic data only, no external input."""

import json
import os
import secrets
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from operations import hashes, verify

BACKEND = Path(__file__).resolve().parents[1] / "backend"
# Run in separate processes so settings, connections and model caches cannot survive restore.
AUDIT = """
import json,sys
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models import Document, DocumentLabel, Label, LabelSet
from app.services.lifecycle import original
from app.services.predictions import classify
from app.scripts.init_demo import NAME
with SessionLocal() as db:
    sid=db.scalar(select(LabelSet.id).where(LabelSet.name==NAME))
    docs=db.scalars(select(Document).order_by(Document.id)).all()
    if sys.argv[1]=="seed":
        lid=db.scalar(select(Label.id).where(Label.label_set_id==sid,Label.name=="Công nghệ"))
        db.add(DocumentLabel(document_id=docs[0].id,label_id=lid))
        db.commit()
    labels=db.execute(select(DocumentLabel.document_id,Label.name).join(Label)).all()
    if len(docs)!=80 or labels!=[(docs[0].id,"Công nghệ")]:
        raise RuntimeError("Incorrect restored documents or assignments")
    for doc in docs:
        original(doc)
    result=classify(db,sid,"Sao lưu cơ sở dữ liệu trên máy chủ")
    if not any(s.name=="Công nghệ" and s.selected for s in result.scores):
        raise RuntimeError("Incorrect prediction")
    print(json.dumps([[(d.id,d.content_hash) for d in docs],list(map(list,labels)),result.model_dump()]))
"""


@contextmanager
def cluster(root):
    root.mkdir(mode=0o700)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    env.update(
        PGHOST=str(root),
        PGDATA=str(root / "db"),
        PGUSER="lab",
        PGDATABASE="postgres",
        DATABASE_URL=f"postgresql+psycopg://lab@/postgres?host={root}",
        SECRET_KEY=secrets.token_hex(32),
        STORAGE_DIR=str(root / "storage"),
    )

    def run(*args):
        return subprocess.check_output(args, cwd=BACKEND, env=env)

    run("initdb", "-U", "lab", "--auth=trust", "--encoding=UTF8", "--locale=C")
    run("pg_ctl", "-l", str(root / "pg.log"), "-o", f"-k {root} -h ''", "start")
    try:
        yield run
    finally:
        run("pg_ctl", "stop")


def lab():
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="dc18-") as folder:
        work = Path(folder)
        source = work / "source"
        dest = work / "restored"
        dump = work / "database.dump"
        archive = work / "storage.tar"
        with cluster(source) as run:
            run(sys.executable, "-m", "alembic", "upgrade", "head")
            run(
                sys.executable,
                "-m",
                "app.scripts.init_demo",
                "tests/fixtures/vi94.jsonl",
                "--activate-demo",
            )
            before = json.loads(run(sys.executable, "-c", AUDIT, "seed"))
            # All writers have exited before the consistent snapshot.
            run("pg_dump", "-Fc", "-f", str(dump), "postgres")
            with tarfile.open(archive, "w") as tar:
                tar.add(source / "storage", arcname="storage")
            (work / "manifest.json").write_text(json.dumps(hashes(work)))
            run(
                "psql",
                "-X",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                "CREATE TABLE after_snapshot AS SELECT 1 AS marker",
            )
        start = time.monotonic()
        verify(work)
        with cluster(dest) as run:
            run("pg_restore", "--exit-on-error", "-d", "postgres", str(dump))
            with tarfile.open(archive) as tar:
                tar.extractall(dest, filter="data")
            after = json.loads(run(sys.executable, "-c", AUDIT, "check"))
            if (
                before != after
                or run("psql", "-XAtc", "SELECT to_regclass('public.after_snapshot')").strip()
            ):
                raise RuntimeError("Snapshot mismatch")
            return dict(
                scope="synthetic",
                restore_seconds=round(time.monotonic() - start, 2),
                originals=len(after[0]),
                assignments=len(after[1]),
                prediction_match=True,
                missing_at_snapshot=0,
                post_snapshot_markers_lost=1,
            )


if __name__ == "__main__":
    print(json.dumps(lab()))
