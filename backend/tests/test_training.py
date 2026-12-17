import hashlib
from types import SimpleNamespace

import joblib
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.ml.training import fit, probabilities
from app.models import ModelVersion, ModelVersionLabel
from app.schemas.training import TrainConfig
from tests.test_annotations import act, edit
from tests.test_datasets import create
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations"]


def approve(client, c, ids):
    assert edit(client, c, ids, 0).status_code == 200
    act(client, c, "submit", 1)
    act(client, c, "review", 2, c.staff, decision="approve")


@pytest.fixture
def draft(client, case):
    c = case
    approve(client, c, [c.a])
    doc = upload(client, c.owner, "Cuộc chiến lịch sử")
    root = f"/api/documents/{doc}"
    other = SimpleNamespace(
        owner=c.owner,
        staff=c.staff,
        edit=root + "/labels?label_set_id=1",
        path=root + "/annotations/1",
    )
    approve(client, other, [c.b])
    versions = create(client, c)
    assert client.post(versions, headers=c.admin, json={}).status_code == 201
    return versions + "/1"


def test_train(client, case, draft, session_factory, storage_dir):
    c = case
    url = draft + "/train"
    assert client.post(url, headers=c.admin, json={}).status_code == 409
    assert client.post(draft + "/freeze", headers=c.admin).status_code == 200
    for actor in (c.other, c.owner):
        assert client.post(url, headers=actor, json={}).status_code == 403
    assert client.post(url, headers=c.admin, json={"threshold": 1}).status_code == 422
    result = client.post(url, headers=c.admin, json={"threshold": 0.45})
    assert result.status_code == 201, result.text
    data = result.json()
    assert data["status"] == "candidate" and data["version"] == 1
    assert data["metrics"]["train_samples"] == 2
    assert data["metrics"]["test"] is None
    assert client.get("/api/models", headers=c.owner).status_code == 403
    assert client.get(f"/api/models/{data['id']}", headers=c.staff).json() == data
    assert client.get("/api/models?label_set_id=1", headers=c.admin).json() == [data]
    with session_factory() as db:
        path = storage_dir / db.get(ModelVersion, data["id"]).artifact_uri
        labels = db.scalars(select(ModelVersionLabel).order_by(ModelVersionLabel.class_index)).all()
        assert [(x.label_id, x.threshold) for x in labels] == [(c.a, 0.45), (c.b, 0.45)]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == data["config"]["sha256"]
    bundle = joblib.load(path)
    assert bundle["label_ids"] == [c.a, c.b]
    assert probabilities(bundle, ["Cuộc chiến lịch sử"]).argmax() == 1
    assert client.post(url, headers=c.admin, json={}).json()["version"] == 2


def sample(text, *ids):
    return dict(text=text, labels=[dict(label_id=i, name=str(i)) for i in ids])


def test_no_leakage_and_metrics():
    bundle, metrics = fit(
        dict(
            train=[sample("trời xanh", 2, 1), sample("biển", 2)],
            validation=[sample("riêng", 3, 2)],
            test=[sample("biển", 2)],
        ),
        TrainConfig(),
    )
    assert "riêng" not in bundle["vectorizer"].vocabulary_
    assert bundle["label_ids"] == [1, 2]
    assert metrics["constant_label_ids"] == [2]
    assert metrics["validation"]["unseen_label_ids"] == [3]
    assert metrics["validation"]["recall_micro"] == 0.5
    assert metrics["test"]["f1_micro"] == 1


def test_single_label():
    _, metrics = fit(
        dict(
            train=[sample("red", 1), sample("blue")],
            validation=[],
            test=[sample("red", 1), sample("blue")],
        ),
        TrainConfig(),
    )
    assert metrics["test"]["f1_macro"] == 1


@pytest.mark.parametrize(
    "rows", [[], [sample("a", 1)], [sample("a", 1), sample("b", 1)], [sample("!", 1), sample("?")]]
)
def test_invalid_train(rows):
    with pytest.raises(ValueError):
        fit(dict(train=rows), TrainConfig())


def test_failed_save(client, case, draft, monkeypatch, storage_dir, session_factory):
    assert client.post(draft + "/freeze", headers=case.admin).status_code == 200

    def fail(*args, **kwargs):
        raise IntegrityError("failure", {}, Exception())

    monkeypatch.setattr("app.services.training.ModelVersionLabel", fail)
    assert client.post(draft + "/train", headers=case.admin, json={}).status_code == 409
    assert not list((storage_dir / "models").iterdir())
    with session_factory() as db:
        assert db.scalar(select(ModelVersion)) is None
