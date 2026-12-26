import hashlib
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.api.routes import documents
from app.core.config import settings
from app.models import Document
from app.scripts.copy_originals import reconcile
from app.services import originals
from tests.test_document_labels import upload


@pytest.fixture()
def bucket(monkeypatch):
    monkeypatch.setattr(settings, "s3_bucket", "dc-test")
    monkeypatch.setattr(settings, "s3_region", "us-east-1")


def test_links(client, make_user, monkeypatch):
    a, b = make_user(), make_user("user2@example.org")
    text = "Tài liệu thử nghiệm"
    i = upload(client, a, text)
    root = f"/api/documents/{i}"
    assert client.post(root + "/download-link", headers=b).status_code == 404
    r = client.post(root + "/download-link", headers=a)
    link = r.json()["url"]
    assert client.get(link, headers=b).status_code == 404
    assert client.get(link).status_code == 401
    assert client.get(link, headers=a).content == text.encode()
    assert (
        client.get(
            link.replace(str(r.json()["expires"]), str(r.json()["expires"] + 1)), headers=a
        ).status_code
        == 403
    )
    monkeypatch.setattr(documents, "time", SimpleNamespace(time=lambda: r.json()["expires"]))
    assert client.get(link, headers=a).status_code == 403
    assert client.delete(root, headers=a).is_success
    assert client.get(link, headers=a).status_code == 404


def test_restart(bucket, client, make_user, session_factory, monkeypatch):
    user = make_user()
    ids = [upload(client, user, "sample " + str(i)) for i in range(2)]
    disk = originals.Disk()
    objects = {}

    class Copy:
        def create(self, k, data):
            if k in objects:
                raise FileExistsError
            objects[k] = data
            if len(objects) == 2:
                raise OSError("interrupt after upload")

        def read(self, k):
            return objects[k]

    with session_factory() as db:
        rows = db.execute(
            select(Document.id, Document.storage_path, Document.content_hash).order_by(Document.id)
        ).all()
        with pytest.raises(OSError):
            reconcile(db, disk, Copy(), True)
        assert settings.original_store == "disk"
        assert reconcile(db, disk, Copy(), True) == dict(verified=2, created=0)
        assert len(objects) == 2
        assert [x.id for x in rows] == ids
        for _, k, h in rows:
            assert hashlib.sha256(objects[k]).hexdigest() == h
        originals.Disk().remove(rows[0].storage_path)
        assert reconcile(db, Copy(), disk, True) == dict(verified=2, created=1)
        objects[rows[0].storage_path] = b"corrupt"
        with pytest.raises(OSError):
            reconcile(db, disk, Copy(), True)
        assert (
            rows
            == db.execute(
                select(Document.id, Document.storage_path, Document.content_hash).order_by(
                    Document.id
                )
            ).all()
        )


def test_s3(bucket, client, make_user, monkeypatch, session_factory):
    boto3 = pytest.importorskip("boto3")
    mock_aws = pytest.importorskip("moto").mock_aws

    from app.scripts.verify_originals import check

    with mock_aws():
        s3 = boto3.client("s3", region_name=settings.s3_region)
        s3.create_bucket(Bucket=settings.s3_bucket)
        monkeypatch.setattr(originals, "role_client", lambda region: s3)
        monkeypatch.setattr(settings, "original_store", "s3")
        a, b = make_user(), make_user("user2@example.org")
        text = "Hợp đồng bản gốc"
        i = upload(client, a, text)
        root = f"/api/documents/{i}"
        with session_factory() as db:
            doc = db.get(Document, i)
            k = doc.storage_path
            assert check(db) == 1
            assert doc.status == "extracted"
            assert doc.content_hash == hashlib.sha256(text.encode()).hexdigest()
            assert not originals.Disk().path(k).exists()
            assert (
                s3.head_object(Bucket=settings.s3_bucket, Key=k)["ServerSideEncryption"] == "AES256"
            )
            with pytest.raises(FileExistsError):
                originals.S3().create(k, b"wrong")
            assert reconcile(db, originals.S3(), originals.Disk(), True) == dict(
                created=1, verified=1
            )
            assert reconcile(db, originals.Disk(), originals.S3(), True) == dict(
                created=0, verified=1
            )
        link = client.post(root + "/download-link", headers=a).json()
        assert client.get(link["url"], headers=a).content == text.encode()
        assert client.get(link["url"], headers=b).status_code == 404
        monkeypatch.setattr(documents, "time", SimpleNamespace(time=lambda: link["expires"]))
        assert client.get(link["url"], headers=a).status_code == 403
        assert client.delete(root, headers=a).is_success
        assert client.delete(root + "/purge?confirm=true", headers=a).is_success
        with pytest.raises(FileNotFoundError):
            originals.S3().read(k)


def test_role_only(monkeypatch):
    boto3 = pytest.importorskip("boto3")
    monkeypatch.setattr(
        boto3,
        "Session",
        lambda **kw: SimpleNamespace(get_credentials=lambda: SimpleNamespace(method="env")),
    )
    with pytest.raises(OSError, match="instance role"):
        originals.role_client("eu-west-1")


def test_incomplete_cutover(client, make_user, session_factory, monkeypatch):
    from app.scripts.verify_originals import check

    user = make_user()
    upload(client, user, "A")
    second = upload(client, user, "B")
    with session_factory() as db:
        assert check(db) == 2
        k = db.get(Document, second).storage_path
        originals.Disk().path(k).write_bytes(b"X")
        with pytest.raises(OSError, match="checksum"):
            check(db)
        assert client.get(f"/api/documents/{second}/original", headers=user).status_code == 409
