import hashlib

import numpy as np
from sqlalchemy import select

from app.models import Document, ModelVersion, Prediction
from tests.test_deployment import post
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]
preview = "/api/predictions/preview"
body = {"label_set_id": 1}
text = "nội dung Cuộc chiến lịch sử"


def test_history_and_switch(client, case, pair):
    c = case
    url = c.root + "/predictions"
    assert client.post(url, headers=c.owner, json=body).status_code == 404
    before = client.get(c.path, headers=c.owner).json()
    post(client, c, "activate", 0, pair[0])
    first = client.post(url, headers=c.owner, json=body)
    assert first.status_code == 201, first.text
    data = first.json()
    assert data["model_version_id"] == pair[0]
    assert data["model_version"] == 1
    assert data["text_sha256"] == hashlib.sha256("nội dung".encode()).hexdigest()
    assert data["scores"][0]["label_id"] == c.a
    assert data["scores"][0]["probability"] > 0.5
    assert data["predicted_label_ids"] == [
        x["label_id"] for x in data["scores"] if x["probability"] >= 0.4
    ]
    post(client, c, "activate", 1, pair[1])
    assert client.post(url, headers=c.staff, json=body).status_code == 404
    second = client.post(url, headers=c.owner, json=body).json()
    assert second["model_version_id"] == pair[1]
    assert second["scores"][0]["threshold"] == 0.6
    assert second["actor_id"] == data["actor_id"]
    post(client, c, "deactivate", 2)
    assert client.get(url + "?label_set_id=1", headers=c.owner).json() == [second, data]
    assert client.get(url + "?offset=1&limit=1", headers=c.owner).json() == [data]
    assert client.get(url + f"?label_set_id={c.sid}", headers=c.owner).json() == []
    assert client.get(url + "/" + str(data["id"]), headers=c.admin).status_code == 404
    assert client.get(url + "/" + str(data["id"]), headers=c.owner).json() == data
    assert client.get(c.path, headers=c.owner).json() == before
    assert client.post(url, headers=c.owner, json=body).status_code == 404


def test_preview(client, case, pair, session_factory):
    c = case
    post(client, c, "activate", 0, pair[0])
    payload = {**body, "text": text}
    assert client.post(preview, json=payload).status_code == 401
    assert client.post(preview, json={**body, "text": "  "}, headers=c.owner).status_code == 422
    result = client.post(preview, json=payload, headers=c.owner).json()
    assert set(result["predicted_label_ids"]) == {c.a, c.b}
    post(client, c, "activate", 1, pair[1])
    result = client.post(preview, json=payload, headers=c.owner).json()
    assert result["predicted_label_ids"] == [] and not result["no_features"]
    assert len(result["scores"]) == 2
    with session_factory() as db:
        assert db.scalar(select(Prediction)) is None


def test_access(client, case, pair):
    c = case
    post(client, c, "activate", 0, pair[0])
    url = c.root + "/predictions"
    assert client.post(url, headers=c.other, json=body).status_code == 404
    assert client.get(url, headers=c.other).status_code == 404
    assert client.post(url, headers=c.owner, json={"label_set_id": c.sid}).status_code == 404
    assert client.post(url, headers=c.owner, json={**body, "model_id": pair[1]}).status_code == 422
    pid = client.post(url, headers=c.owner, json=body).json()["id"]
    assert client.get(f"{url}/{pid}", headers=c.other).status_code == 404
    doc = upload(client, c.other, "khác")
    assert client.get(f"/api/documents/{doc}/predictions/{pid}", headers=c.other).status_code == 404


def test_no_features_and_cascade(client, case, pair, session_factory):
    post(client, case, "activate", 0, pair[0])
    root = f"/api/documents/{upload(client, case.owner, 'zzzwxyz')}"
    result = client.post(root + "/predictions", headers=case.owner, json=body).json()
    assert result["no_features"] and result["scores"] == result["predicted_label_ids"] == []
    assert client.delete(root, headers=case.owner).status_code == 204
    with session_factory() as db:
        assert db.get(Prediction, result["id"]) is not None
    assert client.delete(root + "/purge?confirm=true", headers=case.owner).status_code == 200
    with session_factory() as db:
        assert db.get(Prediction, result["id"]) is None


def test_invalid_inputs(client, case, pair, session_factory, storage_dir):
    post(client, case, "activate", 0, pair[0])
    url = case.root + "/predictions"
    with session_factory() as db:
        db.get(Document, case.doc).status = "failed"
        db.commit()
    assert client.post(url, headers=case.owner, json=body).status_code == 409
    with session_factory() as db:
        db.get(Document, case.doc).status = "extracted"
        (storage_dir / db.get(ModelVersion, pair[0]).artifact_uri).write_bytes(b"bad")
        db.commit()
    assert client.post(url, headers=case.owner, json=body).status_code == 409
    assert client.get(url, headers=case.owner).json() == []


def test_threshold_inclusive(client, case, pair, monkeypatch):
    post(client, case, "activate", 0, pair[0])
    monkeypatch.setattr(
        "app.docclassifier_core.inference.feature_probabilities",
        lambda *_: np.array([[0.4, 0.399999]]),
    )
    r = client.post(case.root + "/predictions", headers=case.owner, json=body)
    assert r.json()["predicted_label_ids"] == [case.a]


def test_adaptive_model_read_only(client, case, pair):
    post(client, case, "activate", 0, pair[0])
    data = client.get(case.root + "/discovery/1/adaptive", headers=case.owner).json()
    assert any(
        hit["label_id"] == case.a and hit["evidence"][0]["source"] == "model"
        for hit in data["matches"]
    )
    assert client.get(case.root + "/predictions?label_set_id=1", headers=case.owner).json() == []
