import pytest
from sqlalchemy import func, select

from app.models import DatasetVersion, DocumentContent, ModelVersion
from tests.test_deployment import post
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]


@pytest.fixture
def flow(client, case, pair):
    post(client, case, "activate", 0, pair[0])
    case.new_doc = upload(client, case.owner, "Cuộc chiến lịch sử và nội dung")
    case.new_root = f"/api/documents/{case.new_doc}"
    case.ann = case.new_root + "/annotations/1"
    pred = client.post(
        case.new_root + "/predictions", headers=case.owner, json={"label_set_id": 1}
    ).json()
    case.pid = pred["id"]
    case.url = case.new_root + f"/predictions/{case.pid}/feedback"
    case.retrain = f"/api/models/{pair[0]}/retrain"
    case.correct = dict(
        share_for_training=True,
        decision="correct",
        label_ids=[case.b],
        expected_revision=0,
        note="Đã đọc lại",
    )
    return case


def test_feedback_retrain(client, flow, pair):
    c = flow
    assert client.post(c.retrain, headers=c.owner, json={}).status_code == 403
    r = client.post(c.url, headers=c.owner, json=c.correct)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "completed" and r.json()["revision"] == 2
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 409
    assert client.post(c.url, headers=c.owner, json=c.correct).status_code == 409
    assert (
        client.post(
            c.ann + "/review", headers=c.staff, json=dict(expected_revision=2, decision="approve")
        ).status_code
        == 200
    )
    event = client.get(c.url, headers=c.owner).json()[0]
    assert event["status"] == "approved" and event["removed"] == [c.a]
    assert (
        client.get(c.ann + "/history", headers=c.owner).json()["items"][1]["prediction_id"] == c.pid
    )
    result = client.post(c.retrain, headers=c.admin, json={})
    assert result.status_code == 201, result.text
    model = result.json()
    assert model["status"] == "candidate" and model["metrics"]["train_samples"] == 3
    assert model["config"]["threshold"] == 0.4
    info = model["config"]["retraining"]
    assert info["feedback_count"] == 1 and info["parent_model_id"] == pair[0]
    versions = f"/api/datasets/{info['dataset_id']}/versions"
    assert info["dataset_version"] == 2
    assert client.get(versions + "/1", headers=c.admin).json()["total"] == 2
    assert client.get(versions + "/2", headers=c.admin).json()["version"]["status"] == "frozen"
    assert client.get("/api/models?status=active", headers=c.staff).json()[0]["id"] == pair[0]


def test_rejection_and_resubmit(client, flow):
    c = flow
    data = dict(share_for_training=True, decision="accept", expected_revision=0)
    assert client.post(c.url, headers=c.staff, json=data).status_code == 404
    r = client.post(c.url, headers=c.owner, json=data)
    assert r.status_code == 200 and len(r.json()["labels"]) == 2
    review = dict(decision="reject", expected_revision=2, note="Kiểm tra")
    assert client.post(c.ann + "/review", headers=c.owner, json=review).status_code == 403
    assert client.post(c.ann + "/review", headers=c.admin, json=review).status_code == 200
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 409
    assert (
        client.post(c.url, headers=c.owner, json={**c.correct, "expected_revision": 3}).status_code
        == 200
    )
    assert [e["status"] for e in client.get(c.url, headers=c.owner).json()] == [
        "completed",
        "rejected",
    ]


def test_guardrails(client, flow, session_factory):
    c = flow
    invalid = {**c.correct, "share_for_training": "true"}
    assert client.post(c.url, headers=c.owner, json=invalid).status_code == 422
    assert client.post(c.url, headers=c.admin, json=c.correct).status_code == 404
    assert client.get(c.url, headers=c.admin).status_code == 404
    assert client.post(c.url, headers=c.other, json=c.correct).status_code == 404
    assert client.get(c.url, headers=c.other).status_code == 404
    assert (
        client.post(c.url.replace(c.new_root, c.root), headers=c.owner, json=c.correct).status_code
        == 404
    )
    for ids in [[c.c], [], [c.a, c.b]]:
        assert (
            client.post(c.url, headers=c.owner, json={**c.correct, "label_ids": ids}).status_code
            == 422
        )
    assert client.get(c.ann, headers=c.owner).json()["revision"] == 0
    with session_factory() as db:
        db.get(DocumentContent, c.new_doc).text = "changed"
        db.commit()
    assert client.post(c.url, headers=c.owner, json=c.correct).status_code == 409


def test_empty(client, flow):
    c = flow
    r = client.post(
        c.url, headers=c.owner, json={**c.correct, "label_ids": [], "confirm_empty": True}
    )
    assert r.json()["confirmed_empty"]
    assert (
        client.post(
            c.ann + "/review", headers=c.staff, json=dict(expected_revision=1, decision="approve")
        ).status_code
        == 200
    )
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 409
    assert client.post(c.retrain, headers=c.admin, json={"include_empty": True}).status_code == 201


def test_failure_rolls_back(client, flow, session_factory, monkeypatch):
    c = flow
    assert client.post(c.url, headers=c.owner, json=c.correct).status_code == 200
    assert (
        client.post(
            c.ann + "/review", headers=c.staff, json=dict(expected_revision=2, decision="approve")
        ).status_code
        == 200
    )

    def fail(*args):
        raise ValueError("failed")

    monkeypatch.setattr("app.services.training.fit", fail)
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 422
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(DatasetVersion)) == 1
        assert db.scalar(select(func.count()).select_from(ModelVersion)) == 2


def test_stale_review(client, flow, session_factory):
    c = flow
    assert client.post(c.url, headers=c.owner, json=c.correct).status_code == 200
    with session_factory() as db:
        db.get(DocumentContent, c.new_doc).text = "Đã thay đổi"
        db.commit()
    assert (
        client.post(
            c.ann + "/review", headers=c.staff, json=dict(expected_revision=2, decision="approve")
        ).status_code
        == 409
    )
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 409


def test_inherited_splits():
    from types import SimpleNamespace

    from app.services.datasets import inherited_splits

    db = SimpleNamespace(
        execute=lambda stmt: [(1, "giữ lại", "test"), (2, "xác thực", "validation")]
    )
    rows = [
        SimpleNamespace(id=i, text=text)
        for i, text in [(1, "giữ lại"), (3, "giữ   lại"), (4, "mới"), (5, "xác thực")]
    ]
    assert inherited_splits(db, 1, rows) == {1: "test", 3: "test", 4: "train", 5: "validation"}


def test_private_ai_feedback_is_editable_and_scoped(client, flow):
    c = flow
    other = c.new_root + f"/labels?label_set_id={c.sid}"
    assert (
        client.put(
            other, headers=c.owner, json=dict(label_ids=[c.c], expected_revision=0)
        ).status_code
        == 200
    )
    first = client.post(c.url, headers=c.owner, json=dict(decision="accept", expected_revision=0))
    assert first.status_code == 200 and first.json()["revision"] == 1
    assert not first.json()["contribution"] and not first.json()["can_withdraw"]
    private = dict(c.correct, share_for_training=False, expected_revision=1)
    assert client.post(c.url, headers=c.owner, json=private).status_code == 200
    assert client.post(c.url, headers=c.owner, json=private).status_code == 409
    assert client.get("/api/reviews?label_set_id=1", headers=c.admin).json() == []
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 409
    current = client.get(c.ann, headers=c.owner).json()
    assert [x["label_id"] for x in current["labels"]] == [c.b]
    assert [x["label_id"] for x in client.get(other, headers=c.owner).json()] == [c.c]
    assert [x["status"] for x in client.get(c.url, headers=c.owner).json()] == ["saved", "saved"]
    assert (
        client.post(
            c.ann + "/submit",
            headers=c.owner,
            json=dict(share_for_training=True, expected_revision=2),
        ).status_code
        == 200
    )
    assert (
        client.put(
            c.new_root + "/labels?label_set_id=1",
            headers=c.owner,
            json=dict(label_ids=[c.a], expected_revision=3),
        ).status_code
        == 200
    )
    assert (
        client.post(
            c.ann + "/review", headers=c.staff, json=dict(expected_revision=3, decision="approve")
        ).status_code
        == 200
    )
    assert client.post(c.retrain, headers=c.admin, json={}).status_code == 201
    assert [x["status"] for x in client.get(c.url, headers=c.owner).json()] == [
        "approved",
        "saved",
        "saved",
    ]
    assert (
        client.post(
            c.ann + "/withdraw", headers=c.owner, json=dict(expected_revision=5)
        ).status_code
        == 200
    )
    assert client.get(c.url, headers=c.owner).json()[0]["status"] == "withdrawn"


def test_organization_quality(client, flow):
    c = flow
    assert client.post(c.url, headers=c.owner, json=c.correct).is_success
    url = "/api/documents/organization/1"
    data = client.get(url, headers=c.owner).json()
    assert data["quality"]["total"] == data["quality"]["corrected"] == 1
    assert any(x["name"] == "Drama" and x["kind"] == "removed" for x in data["quality"]["changes"])
    assert data["folders"] == [
        dict(id=c.b, name="History", total=2),
        dict(id=c.a, name="Drama", total=1),
    ]
    other = client.get(url, headers=c.other).json()
    assert other["quality"]["total"] == 0 and other["folders"] == []
