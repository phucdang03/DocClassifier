"""Disposable source and recovery containers only. Never point at production."""

import os
import shutil
import subprocess
import time

import boto3
import pytest
from moto import mock_aws
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Document, Label
from app.scripts.copy_originals import reconcile
from app.scripts.recovery26 import compare, inventory, verify_revocations, withdrawals
from app.services import contributions, originals
from tests.test_annotations import act
from tests.test_deployment import post

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]


@pytest.fixture
def source(monkeypatch):
    monkeypatch.setattr(settings, "s3_region", "us-east-1")
    monkeypatch.setattr(settings, "s3_bucket", "snapshot26")
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="snapshot26")
        s3.create_bucket(Bucket="recovery26")
        monkeypatch.setattr(originals, "role_client", lambda region: s3)
        yield originals.S3()


def test_restore(source, client, case, pair, session_factory, storage_dir, monkeypatch, tmp_path):
    post(client, case, "activate", 0, pair[0])
    with session_factory() as db:
        url = db.get_bind().url
        schema = db.scalar(text("select current_schema()"))
        assert url.host == "postgres-test" and schema.startswith("doc_test_")
        env = dict(
            os.environ, PGUSER=url.username, PGPASSWORD=url.password, PGDATABASE=url.database
        )
        reconcile(db, originals.Disk(), source, True)
        expected = inventory(db, source)
        assert expected["model_versions"][0] == 2 and expected["labels"][0] > 0
        backup = subprocess.check_output(
            ["pg_dump", "-h", url.host, "-n", schema, "--no-owner", "--no-acl"], env=env
        )
        snapshot = tmp_path / "snapshot"
        shutil.copytree(storage_dir / "models", snapshot / "models")
        cut = time.monotonic()
    act(client, case, "withdraw", 3)
    with session_factory() as db:
        latest = withdrawals(db)
        assert len(latest) == 1
        count = len(list(db.scalars(select(Document))))
    started = time.monotonic()
    # PG17+ clients emit a setting absent on the PG16 test server.
    sql = backup.replace(b"SET transaction_timeout = 0;\n", b"", 1)
    subprocess.run(
        ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", "postgres-recovery", "-1"],
        env=env,
        input=sql,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    engine = create_engine(url.set(host="postgres-recovery"))
    dest = tmp_path / "restored"
    shutil.copytree(snapshot / "models", dest / "models")
    monkeypatch.setattr(settings, "s3_region", "us-east-1")
    monkeypatch.setattr(settings, "s3_bucket", "recovery26")
    with Session(engine) as db:
        assert db.scalar(text("SELECT public.vector_dims('[1,2]'::public.vector)")) == 2
        store = originals.S3()
        copied = reconcile(db, source, store, True)
        monkeypatch.setattr(settings, "storage_dir", dest)
        assert copied["verified"] == count > 0
        compare(db, store, expected)
        with pytest.raises(ValueError, match="Missing withdrawals"):
            verify_revocations(db, latest)
        doc, sid, _ = next(iter(latest))
        contributions.withdraw(db, doc, sid)
        db.commit()
        verify_revocations(db, latest)
        clean = inventory(db, store)
        duration = time.monotonic() - started
        artifact = next((dest / "models").glob("*.joblib"))
        content = artifact.read_bytes()
        artifact.write_bytes(b"corrupt")
        with pytest.raises(OSError, match="checksum"):
            compare(db, store, clean)
        artifact.write_bytes(content)
        key = db.scalar(select(Document.storage_path))
        store.remove(key)
        with pytest.raises(OSError):
            compare(db, store, clean)
        store.create(key, source.read(key))
        db.scalar(select(Label)).name = "wrong"
        db.flush()
        with pytest.raises(ValueError, match="Snapshot mismatch"):
            compare(db, store, clean)
        db.rollback()
        compare(db, store, clean)
        print(
            f"PASS TC26.1 files={count} lost_files=0 withdrawals={len(latest)} models=2 recovery_s={duration:.3f} snapshot_age_s={started - cut:.3f}"
        )
    engine.dispose()
