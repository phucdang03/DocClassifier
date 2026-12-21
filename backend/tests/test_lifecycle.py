"""TC16.1–3: originals, isolation, retention and recovery."""

import hashlib
from pathlib import Path

from app.models import Document
from app.services.documents import claim_extraction, process_document
from tests import samples
from tests.test_annotations import act, edit
from tests.test_datasets import create
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]
ROOT = "/api/documents"


def test_private_original(client, case, session_factory):
    c = case
    data = samples.pdf_bytes()
    item = client.post(
        ROOT, headers=c.owner, files={"file": ("Hồ sơ.pdf", data, "application/pdf")}
    ).json()
    url = f"{ROOT}/{item['id']}/original"
    for actor in [c.staff, c.other]:
        assert client.get(url, headers=actor).status_code == 404
    assert client.get(url).status_code == 401
    response = client.get(url, headers=c.owner)
    assert response.status_code == 200 and response.headers["content-type"] == "application/pdf"
    assert "no-store" in response.headers["cache-control"]
    assert hashlib.sha256(response.content).digest() == hashlib.sha256(data).digest()
    with session_factory() as db:
        doc = db.get(Document, item["id"])
        doc.storage_path = "../outside.pdf"
        db.commit()
    assert client.get(url, headers=c.owner).status_code == 409


def test_trash_restore(client, case):
    c = case
    edit(client, c, [c.a], 0)
    act(client, c, "submit", 1)
    client.patch(c.root, json={"folder": "Chung", "favorite": True}, headers=c.owner)
    assert client.delete(c.root, headers=c.owner).status_code == 204
    for path in [c.root, c.root + "/content", c.root + "/original", c.path]:
        assert client.get(path, headers=c.owner).status_code == 404
    for path in ["?search=noi+dung", "?favorite=true", f"?label_id={c.a}"]:
        assert client.get(ROOT + path, headers=c.owner).json()["total"] == 0
    assert client.get("/api/reviews?label_set_id=1", headers=c.staff).json() == []
    assert client.get(ROOT + "/folders", headers=c.owner).json() == []
    assert client.post(c.root + "/reextract", headers=c.owner).status_code == 404
    assert client.get(ROOT + "/trash", headers=c.owner).json()["total"] == 1
    for actor in [c.other, c.staff]:
        assert client.get(ROOT + "/trash", headers=actor).json()["total"] == 0
        assert client.get(c.root + "/retention", headers=actor).status_code == 404
        assert client.delete(c.root + "/purge?confirm=true", headers=actor).status_code == 404
        assert client.post(c.root + "/restore", headers=actor).status_code == 404
    restored = client.post(c.root + "/restore", headers=c.owner).json()
    assert restored["id"] == c.doc and restored["folder"] is None and restored["favorite"]
    assert restored["labels"][0]["id"] == c.a
    assert client.get(c.path, headers=c.owner).json()["revision"] == 2
    other = upload(client, c.owner, "Tài liệu thứ hai")
    for path in [c.root, f"{ROOT}/{other}"]:
        client.patch(path, json={"folder": "Chung"}, headers=c.owner)
    client.delete(c.root, headers=c.owner)
    assert client.post(c.root + "/restore", headers=c.owner).json()["folder"] == "Chung"


def test_dataset_retained(client, case):
    c = case
    edit(client, c, [c.a], 0)
    act(client, c, "submit", 1)
    act(client, c, "review", 2, c.staff, decision="approve")
    versions = create(client, c)
    assert client.post(versions, headers=c.admin, json={}).status_code == 201
    assert client.post(versions + "/1/freeze", headers=c.admin).status_code == 200
    client.delete(c.root, headers=c.owner)
    assert client.post(versions, headers=c.admin, json={}).status_code == 409
    train = client.post(versions + "/1/train", headers=c.admin, json={})
    assert train.status_code == 409 and "thùng rác" in train.text
    info = client.get(c.root + "/retention", headers=c.owner).json()
    assert info["blocked"] and info["dataset_versions"] == info["contributions"] == 1
    assert info["delete_at"] is None and "sao lưu" in info["copies"]
    result = client.delete(c.root + "/purge?confirm=true", headers=c.owner)
    assert result.status_code == 409 and result.json()["detail"] == info
    assert client.post(c.root + "/restore", headers=c.owner).status_code == 200
    assert client.get(c.root + "/original", headers=c.owner).content == "nội dung".encode()


def test_purge_retry(client, case, monkeypatch):
    c = case
    path = c.root + "/purge?confirm=true"
    assert client.delete(path, headers=c.owner).status_code == 404
    client.delete(c.root, headers=c.owner)
    assert client.delete(c.root + "/purge", headers=c.owner).status_code == 400

    def fail(*args, **kwargs):
        raise PermissionError

    with monkeypatch.context() as m:
        m.setattr(Path, "unlink", fail)
        assert client.delete(path, headers=c.owner).status_code == 409
    assert client.post(c.root + "/restore", headers=c.owner).status_code == 409
    assert client.get(ROOT + "/trash", headers=c.owner).json()["items"][0]["purge_pending"]
    result = client.delete(path, headers=c.owner).json()
    assert result["online_removed"] and "sao lưu" in result["copies"]
    assert client.get(ROOT + "/trash", headers=c.owner).json()["total"] == 0


def test_worker_cancelled(client, case, session_factory):
    c = case
    with session_factory() as db:
        doc = db.get(Document, c.doc)
        doc.status = "failed"
        db.commit()
        token = claim_extraction(db, c.doc)
    assert token
    client.delete(c.root, headers=c.owner)
    with session_factory() as db:
        assert claim_extraction(db, c.doc) is None
    client.post(c.root + "/restore", headers=c.owner)
    process_document(c.doc, session_factory, token)
    assert client.get(c.root, headers=c.owner).json()["status"] == "failed"


def test_model_references(client, case, pair):
    assert client.delete(case.root, headers=case.owner).status_code == 204
    info = client.get(case.root + "/retention", headers=case.owner).json()
    assert info["models"] == len(pair) == 2 and info["dataset_versions"] == 1
    assert client.delete(case.root + "/purge?confirm=true", headers=case.owner).status_code == 409
    assert client.post(case.root + "/restore", headers=case.owner).status_code == 200
    act(client, case, "withdraw", 3)
    client.delete(case.root, headers=case.owner)
    assert client.get(case.root + "/retention", headers=case.owner).json()["blocked"]
