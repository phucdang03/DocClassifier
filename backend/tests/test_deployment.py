import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import ModelVersion, ModelVersionLabel

pytest_plugins = ["tests.test_annotations", "tests.test_training"]
base = "/api/label-sets/1/deployment"


@pytest.fixture
def pair(client, case, draft):
    assert client.post(draft + "/freeze", headers=case.admin).status_code == 200
    return [
        client.post(draft + "/train", headers=case.admin, json={"threshold": t}).json()["id"]
        for t in (0.4, 0.6)
    ]


def post(client, c, action, rev, mid=None, code=200):
    body = dict(expected_revision=rev, note="Đã kiểm tra")
    if mid is not None:
        body["model_id"] = mid
    res = client.post(base + "/" + action, json=body, headers=c.admin)
    assert res.status_code == code, res.text
    return res.json()


def test_lifecycle(client, case, pair):
    a, b = pair
    c = case
    assert client.get(base, headers=c.staff).json() == dict(
        label_set_id=1, revision=0, active_id=None
    )
    assert client.get(base + "/readiness", headers=c.admin).status_code == 404
    assert client.post(f"/api/models/{a}/verify", headers=c.staff).json()["verified"]
    post(client, c, "rollback", 0, a, 409)
    assert post(client, c, "activate", 0, a)["previous_id"] is None
    post(client, c, "activate", 0, b, 409)
    assert post(client, c, "activate", 1, b)["previous_id"] == a
    assert client.get(base + "/readiness", headers=c.staff).json()["model_id"] == b
    assert post(client, c, "rollback", 2, a)["active_id"] == a
    models = client.get("/api/models?status=active", headers=c.staff).json()
    assert [m["id"] for m in models] == [a]
    assert post(client, c, "deactivate", 3)["active_id"] is None
    post(client, c, "deactivate", 4, code=409)
    post(client, c, "rollback", 4, b)
    events = client.get(base + "/history?limit=3&offset=1", headers=c.staff).json()
    assert [e["revision"] for e in events] == [4, 3, 2]
    assert events[0]["actor_id"] and events[0]["note"] == "Đã kiểm tra"


def test_scope_and_permissions(client, case, pair):
    data = dict(model_id=pair[0], expected_revision=0, note="deploy")
    assert client.post(base + "/activate", headers=case.owner, json=data).status_code == 403
    assert client.get(base, headers=case.owner).status_code == 403
    assert (
        client.post(
            base.replace("/1/", f"/{case.sid}/") + "/activate", headers=case.admin, json=data
        ).status_code
        == 404
    )
    assert (
        client.post(base + "/activate", headers=case.admin, json={**data, "note": " "}).status_code
        == 422
    )


@pytest.mark.parametrize("problem", ["missing", "digest", "path", "version", "mapping"])
def test_reject_bad_target(client, case, pair, session_factory, storage_dir, problem, monkeypatch):
    a, b = pair
    post(client, case, "activate", 0, a)
    with session_factory() as db:
        model = db.get(ModelVersion, b)
        path = storage_dir / model.artifact_uri
        if problem == "missing":
            path.unlink()
        elif problem == "digest":
            path.write_bytes(b"broken")
            monkeypatch.setattr(
                "app.services.model_loader.joblib.load",
                lambda *_: pytest.fail("loaded before verification"),
            )
        elif problem == "path":
            model.artifact_uri = "../file.joblib"
        elif problem == "version":
            model.config = {**model.config, "sklearn_version": "invalid"}
        else:
            db.scalar(
                select(ModelVersionLabel).where(ModelVersionLabel.model_version_id == b)
            ).threshold = 0.1
        db.commit()
    post(client, case, "activate", 1, b, 409)
    assert client.get(base, headers=case.admin).json() == dict(
        label_set_id=1, revision=1, active_id=a
    )


def test_transaction_rollback(client, case, pair, session_factory, monkeypatch):
    a, b = pair
    post(client, case, "activate", 0, a)

    def fail(*args, **kwargs):
        raise IntegrityError("forced", {}, Exception())

    with monkeypatch.context() as patch:
        patch.setattr(session_factory.class_, "commit", fail)
        post(client, case, "activate", 1, b, 409)
    assert client.get(base, headers=case.admin).json()["active_id"] == a
    assert post(client, case, "activate", 1, b)["revision"] == 2
