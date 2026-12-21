from datetime import datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import patch

import pytest
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models import (
    Dataset,
    DatasetItem,
    DatasetItemLabel,
    DatasetVersion,
    Document,
    DocumentContent,
    Label,
    LabelSet,
    ModelVersion,
    ModelVersionLabel,
    User,
)
from app.services import documents as service
from tests.test_document_labels import upload


def seed(db):
    user = User(email="local@example.org", password_hash="unused")
    db.add(user)
    db.commit()
    return user


def file():
    return UploadFile(BytesIO("Tiếng Việt".encode()), filename="demo.txt")


def test_post_commit_refresh_failure_keeps_file(session_factory):
    with session_factory() as db:
        user = seed(db)
        with (
            patch.object(db, "refresh", side_effect=RuntimeError("refresh")),
            pytest.raises(RuntimeError, match="refresh"),
        ):
            service.save_upload(db, user, file())
    with session_factory() as db:
        doc = db.scalar(select(Document))
        assert service.absolute_path(doc).read_text(encoding="utf8") == "Tiếng Việt"
        assert doc.status == "uploaded"


def test_before_commit_failure_cleans_file(session_factory, storage_dir):
    with session_factory() as db:
        user = seed(db)
        with (
            patch.object(db, "commit", side_effect=RuntimeError("commit")),
            pytest.raises(RuntimeError, match="commit"),
        ):
            service.save_upload(db, user, file())
    with session_factory() as db:
        assert db.scalar(select(Document)) is None
        assert not list(storage_dir.rglob("*.txt"))


def test_expired_work_can_be_retried(client, session_factory, make_user):
    user = make_user()
    with session_factory() as db:
        doc = service.save_upload(db, db.scalar(select(User)), file())
        previous = service.claim_extraction(db, doc.id)
        assert previous and service.claim_extraction(db, doc.id) is None
        path = f"/api/documents/{doc.id}"
        assert client.post(path + "/reextract", headers=user).status_code == 409
        assert service.recover_expired(db) == 0
        db.refresh(doc)
        doc.extraction_started_at = datetime.now(timezone.utc) - timedelta(
            seconds=settings.extraction_timeout_seconds + 1
        )
        db.commit()
    assert client.post(path + "/reextract", headers=user).status_code == 200
    assert client.get(path + "/content", headers=user).json()["text"] == "Tiếng Việt"
    assert client.post(path + "/reextract", headers=user).status_code == 409


@pytest.mark.parametrize("failure", [False, True])
def test_old_worker_cannot_overwrite_new_run(session_factory, monkeypatch, failure):
    with session_factory() as db:
        doc = service.save_upload(db, seed(db), file())
        old = service.claim_extraction(db, doc.id)
    real = service.extract

    def slow(path, kind):
        with session_factory() as db:
            current = db.get(Document, doc.id)
            current.extraction_started_at = None
            db.commit()
            assert service.recover_expired(db) == 1
            db.refresh(current)
            assert current.status == "failed"
            token = service.claim_extraction(db, doc.id)
            assert token and token != old
        monkeypatch.setattr(service, "extract", real)
        service.process_document(doc.id, session_factory, token)
        if failure:
            raise service.ExtractionError("expired")
        result = real(path, kind)
        result.text = "old"
        return result

    monkeypatch.setattr(service, "extract", slow)
    service.process_document(doc.id, session_factory, old)
    with session_factory() as db:
        assert db.get(Document, doc.id).status == "extracted"
        assert db.get(DocumentContent, doc.id).text == "Tiếng Việt"


def test_user_scope(client, make_user):
    owner = make_user()
    other = make_user("other@example.org")
    admin = make_user("admin@example.org", role="admin")
    doc = upload(client, owner)
    path = f"/api/documents/{doc}"
    assert client.get(path + "/content", headers=other).status_code == 404
    assert client.post(path + "/reextract", headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.post("/api/labels", json={"name": "test"}, headers=other).status_code == 403
    assert client.get(path + "/content", headers=admin).status_code == 404
    assert client.delete(path, headers=admin).status_code == 404
    assert client.delete(path, headers=owner).status_code == 204


def test_independent_sets_and_stats(client, make_user):
    admin = make_user(role="admin")

    def post(url, **body):
        response = client.post("/api/" + url, headers=admin, json=body)
        assert response.status_code == 201
        return response.json()["id"]

    sid = post("label-sets", name="Movies")
    first = post("labels", name="Drama")
    second = post("labels", name="Drama", label_set_id=sid)
    one = upload(client, admin, "One")
    two = upload(client, admin, "Two")

    def put(doc, scope, ids):
        return client.put(
            f"/api/documents/{doc}/labels?label_set_id={scope}",
            json={"label_ids": ids},
            headers=admin,
        )

    assert put(one, 1, [first]).status_code == 200
    assert put(two, sid, [second]).status_code == 200
    assert put(one, sid, [second]).status_code == 200
    assert put(one, sid, [first]).status_code == 422
    url = f"/api/documents/{one}/labels"
    assert client.get(url + f"?label_set_id={sid}", headers=admin).json()[0]["label_id"] == second
    assert put(one, sid, []).json() == []
    assert [item["label_id"] for item in client.get(url, headers=admin).json()] == [first]
    stats = "/api/labels/stats"
    all_stats = client.get(stats, headers=admin).json()
    assert all_stats["unlabeled_documents"] == 0
    assert {item["label_set_id"] for item in all_stats["labels"]} == {1, sid}
    for scope, label in [(1, first), (sid, second)]:
        report = client.get(stats + f"?label_set_id={scope}", headers=admin).json()
        assert report["total_extracted_documents"] == 2 and report["unlabeled_documents"] == 1
        assert report["labels"] == [
            dict(
                label_id=label,
                label_set_id=scope,
                name="Drama",
                is_active=True,
                labeled_documents=1,
            )
        ]
    assert client.get(stats + "?label_set_id=9999", headers=admin).status_code == 404
    assert put(one, 9999, []).status_code == 404


def test_ml_scopes_reject_cross_set_data(session_factory):
    with session_factory() as db:
        doc = service.save_upload(db, seed(db), file())
        scope = LabelSet(name="Music")
        db.add(scope)
        db.flush()
        good = Label(name="Jazz", label_set_id=scope.id)
        bad = Label(name="Jazz")
        data = Dataset(name="training", label_set_id=scope.id)
        db.add_all([good, bad, data])
        db.flush()
        version = DatasetVersion(dataset_id=data.id, version=1)
        db.add(version)
        db.flush()
        item = DatasetItem(
            document_id=doc.id, dataset_version_id=version.id, split="train", text_snapshot="music"
        )
        db.add(item)
        db.flush()

        def model(sid):
            return ModelVersion(
                dataset_version_id=version.id,
                label_set_id=sid,
                version=1,
                algorithm="test",
                artifact_uri="example",
                preprocessing_version="1",
            )

        valid = model(scope.id)
        db.add(valid)
        db.flush()
        db.add_all(
            [
                DatasetItemLabel(item_id=item.id, label_id=good.id, name_snapshot=good.name),
                ModelVersionLabel(
                    model_version_id=valid.id, label_id=good.id, class_index=0, threshold=0.5
                ),
            ]
        )
        db.commit()
        assert item.label_set_id == version.label_set_id == scope.id
        for obj in [
            model(1),
            DatasetVersion(dataset_id=data.id, label_set_id=1, version=2),
            DatasetItemLabel(item_id=item.id, label_id=bad.id, name_snapshot=bad.name),
            ModelVersionLabel(
                model_version_id=valid.id, label_id=bad.id, class_index=1, threshold=0.5
            ),
        ]:
            with pytest.raises(IntegrityError), db.begin_nested():
                db.add(obj)
                db.flush()
        with pytest.raises(IntegrityError), db.begin_nested():
            good.label_set_id = 1
            db.flush()


def test_startup_recovers_legacy_jobs_only(session_factory, client):
    from fastapi.testclient import TestClient

    from app.main import app

    with session_factory() as db:
        user = seed(db)
        stale = service.save_upload(db, user, file())
        stale.status = "extracting"
        db.commit()
        recent = service.save_upload(
            db, user, UploadFile(BytesIO(b"second"), filename="second.txt")
        )
        token = service.claim_extraction(db, recent.id)
        assert token
    with TestClient(app), session_factory() as db:
        assert db.get(Document, stale.id).status == "failed"
        assert db.get(Document, recent.id).extraction_token == token
        assert db.get(Document, recent.id).status == "extracting"


def test_stats_for_empty_label_set(client, make_user):
    admin = make_user(role="admin")
    upload(client, admin)
    sid = client.post("/api/label-sets", json={"name": "Empty"}, headers=admin).json()["id"]
    result = client.get(f"/api/labels/stats?label_set_id={sid}", headers=admin)
    assert result.status_code == 200
    assert result.json() == {"labels": [], "unlabeled_documents": 1, "total_extracted_documents": 1}


def test_interrupted_upload_recovery(client, session_factory, make_user):
    owner = make_user()
    with session_factory() as db:
        doc = service.save_upload(db, db.scalar(select(User)), file())
        path = f"/api/documents/{doc.id}"
        assert service.recover_expired(db) == 0
        doc.created_at = datetime.now(timezone.utc) - timedelta(
            seconds=settings.extraction_timeout_seconds + 5
        )
        db.commit()

    with session_factory() as db:
        assert service.recover_expired(db) == 1
        assert service.recover_expired(db) == 0
    assert client.get(path, headers=owner).json()["status"] == "failed"
    assert client.post(path + "/reextract", headers=owner).status_code == 200
    assert client.get(path + "/content", headers=owner).json()["text"] == "Tiếng Việt"
    assert client.post(path + "/reextract", headers=owner).status_code == 409


def test_old_upload_with_fresh_claim_is_not_expired(session_factory):
    with session_factory() as db:
        doc = service.save_upload(db, seed(db), file())
        doc.created_at = datetime.now(timezone.utc) - timedelta(days=1)
        db.commit()
        assert service.claim_extraction(db, doc.id)
        assert service.recover_expired(db) == 0
        assert service.claim_extraction(db, doc.id) is None
