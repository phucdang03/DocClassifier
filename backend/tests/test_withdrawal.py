"""TC12.3 — consent boundaries across review, snapshot versions and models."""

from sqlalchemy import select

from app.models import DatasetItem, DatasetVersion, TrainingContribution
from tests.test_annotations import act, edit
from tests.test_datasets import create
from tests.test_deployment import base, post

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]


def test_withdraw_pending_in_one_set_only(client, case):
    c = case
    act(client, c, "submit", 0, confirm_empty=True)
    assert (
        client.post(
            c.root + f"/annotations/{c.sid}/submit",
            headers=c.owner,
            json=dict(share_for_training=True, expected_revision=0, confirm_empty=True),
        ).status_code
        == 200
    )
    act(client, c, "withdraw", 1, c.other, 404)
    act(client, c, "withdraw", 0, code=409)
    act(client, c, "withdraw", 1)
    act(client, c, "withdraw", 2, code=409)
    act(client, c, "review", 1, c.staff, 404, decision="approve")
    assert not client.get("/api/reviews?label_set_id=1", headers=c.staff).json()
    assert len(client.get(f"/api/reviews?label_set_id={c.sid}", headers=c.staff).json()) == 1


def test_consent_and_snapshot_versions(client, case, session_factory):
    c = case
    path = create(client, c)

    def build(expected):
        response = client.post(path, headers=c.admin, json={})
        assert response.status_code == expected, response.text
        return response.json()

    assert edit(client, c, [c.a], 0).status_code == 200
    build(409)
    act(client, c, "submit", 1)
    build(409)
    act(client, c, "review", 2, c.staff, decision="approve")
    assert edit(client, c, [c.b], 3).status_code == 200
    assert build(201)["version"] == 1
    assert client.get(path + "/1/items", headers=c.admin).json()[0]["labels"][0]["label_id"] == c.a
    assert client.post(path + "/1/freeze", headers=c.admin).status_code == 200
    assert build(201)["version"] == 2
    out = act(client, c, "withdraw", 4)
    assert not out["contribution"] and not out["can_withdraw"]
    assert out["labels"][0]["label_id"] == c.b
    build(409)
    assert all(v["withdrawal_affected"] for v in client.get(path, headers=c.admin).json())
    for suffix in ("/1", "/1/items", "/1/export", "/2/items"):
        assert client.get(path + suffix, headers=c.admin).status_code == 409
    for suffix in ("/1/train", "/2/freeze"):
        assert client.post(path + suffix, headers=c.admin, json={}).status_code == 409
    act(client, c, "submit", 5)
    act(client, c, "review", 6, c.staff, decision="approve")
    assert build(201)["version"] == 3
    assert client.get(path + "/3/items", headers=c.admin).json()[0]["labels"][0]["label_id"] == c.b
    assert client.get(path + "/1/export", headers=c.admin).status_code == 409
    with session_factory() as db:
        grants = db.scalars(
            select(TrainingContribution).order_by(TrainingContribution.revision)
        ).all()
        assert list(
            db.scalars(select(DatasetItem.submission_revision).order_by(DatasetItem.id))
        ) == [2, 2, 6]
        assert len(grants) == 2 and grants[0].withdrawn_at and grants[1].withdrawn_at is None
        assert list(
            db.scalars(select(DatasetVersion.withdrawal_affected).order_by(DatasetVersion.version))
        ) == [True, True, False]


def test_withdrawal_quarantines_models_and_spares_unrelated_data(client, case, draft, pair):
    c = case
    post(client, c, "activate", 0, pair[0])
    assert client.get(base + "/readiness", headers=c.staff).status_code == 200
    act(client, c, "withdraw", 3)
    assert client.get(base, headers=c.staff).json()["withdrawal_affected"]
    assert client.get(base + "/readiness", headers=c.staff).status_code == 409
    assert (
        client.post(c.root + "/predictions", headers=c.owner, json={"label_set_id": 1}).status_code
        == 409
    )
    assert client.get("/api/models", headers=c.admin).json() == []
    assert (
        client.post(f"/api/models/{pair[0]}/retrain", headers=c.admin, json={}).status_code == 404
    )
    post(client, c, "activate", 1, pair[1], code=409)
    versions = draft.rsplit("/", 1)[0]
    assert client.post(versions, headers=c.admin, json={}).status_code == 201
    items = client.get(versions + "/2/items", headers=c.admin).json()
    assert len(items) == 1 and items[0]["document_id"] != c.doc


def test_withdraw_during_fit_prevents_publication(client, case, draft, monkeypatch, storage_dir):
    from app.services import training

    actual_fit = training.fit

    def fit_then_withdraw(*args):
        result = actual_fit(*args)
        act(client, case, "withdraw", 3)
        return result

    monkeypatch.setattr(training, "fit", fit_then_withdraw)
    assert client.post(draft + "/freeze", headers=case.admin).status_code == 200
    assert client.post(draft + "/train", headers=case.admin, json={}).status_code == 409
    assert not list((storage_dir / "models").glob("*.joblib"))
    assert client.get("/api/models", headers=case.admin).json() == []
