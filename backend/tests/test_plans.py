import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.models import ActionPlan, AnnotationEvent, Document, DocumentContent, DocumentLabel, Label
from app.services import plans
from tests.test_document_labels import upload


@pytest.fixture()
def batch(client, make_user):
    user = make_user(role="admin")
    ids = [upload(client, user, f"Hợp đồng thuê nhà {i}") for i in range(2)]
    r = client.post(
        "/api/plans", headers=user, json=dict(query="thuê nhà", folder="Nhà ở", label="Nhà ở")
    )
    assert r.status_code == 201, r.text
    p = r.json()
    url = "/api/plans/" + p["id"]
    return user, ids, url, dict(version=p["version"], document_ids=ids)


def approve(client, batch):
    a, _, url, body = batch
    r = client.post(url + "/confirm", headers=a, json=body)
    assert r.is_success, r.text
    return dict(version=body["version"], key=r.json()["key"])


def test_binding(client, batch, make_user, session_factory, monkeypatch):
    a, ids, url, body = batch
    b = make_user("other@example.com")
    assert client.post(url + "/confirm", headers=b, json=body).status_code == 404
    assert (
        client.post(url + "/confirm", headers=a, json={**body, "version": "0" * 64}).status_code
        == 409
    )
    assert (
        client.post(url + "/confirm", headers=a, json={**body, "document_ids": [5555]}).status_code
        == 422
    )
    auth = approve(client, batch)
    assert client.post(url + "/execute", headers=b, json=auth).status_code == 404
    assert (
        client.post(url + "/execute", headers=a, json={**auth, "key": "0" * 64}).status_code == 409
    )
    assert (
        client.post(url + "/confirm", headers=a, json={**body, "document_ids": ids[:1]}).status_code
        == 409
    )
    clock = plans.now()
    with monkeypatch.context() as m:
        m.setattr(plans, "now", lambda: clock + 901)
        assert client.post(url + "/execute", headers=a, json=auth).status_code == 410
    with session_factory() as db:
        p = db.get(ActionPlan, url.split("/")[-1])
        p.payload = {**p.payload, "sid": 999}
        db.commit()
    assert client.post(url + "/execute", headers=a, json=auth).status_code == 409


@pytest.mark.parametrize("confirmed", [False, True])
def test_cancel(client, batch, session_factory, confirmed):
    a, ids, url, body = batch
    auth = approve(client, batch) if confirmed else dict(version=body["version"], key="0" * 64)
    assert client.post(url + "/cancel", headers=a).json()["state"] == "cancelled"
    assert client.post(url + "/execute", headers=a, json=auth).status_code == 409
    assert client.post(url + "/confirm", headers=a, json=body).status_code == 409
    with session_factory() as db:
        assert not db.scalar(select(Label))
        assert all(db.get(Document, i).folder is None for i in ids)


def test_partial_scope(client, batch):
    a, ids, url, _ = batch
    auth = approve(client, batch)
    assert client.delete(f"/api/documents/{ids[0]}", headers=a).is_success
    result = client.post(url + "/execute", headers=a, json=auth).json()
    assert result["success"] == 1 and result["results"] == {
        str(ids[0]): "unavailable",
        str(ids[1]): "done",
    }
    assert "Nhà ở" not in client.get(url, headers=a).text
    assert client.post(url + "/cancel", headers=a).status_code == 409


def test_selection_and_change(client, batch, session_factory):
    a, ids, url, body = batch
    body["document_ids"] = ids[:1]
    auth = approve(client, batch)
    with session_factory() as db:
        db.get(DocumentContent, ids[0]).text = "Nội dung khác"
        db.commit()
    r = client.post(url + "/execute", headers=a, json=auth).json()
    assert r["results"] == {str(ids[0]): "changed"}
    with session_factory() as db:
        assert not db.scalar(select(DocumentLabel))


def test_interrupt(client, batch, monkeypatch, session_factory):
    a, ids, url, _ = batch
    auth = approve(client, batch)
    original = plans.apply_item
    first = []

    def interrupted(*args):
        if first:
            raise RuntimeError("interrupt")
        first.append(args[-1])
        return original(*args)

    with monkeypatch.context() as m:
        m.setattr(plans, "apply_item", interrupted)
        with pytest.raises(RuntimeError, match="interrupt"):
            client.post(url + "/execute", headers=a, json=auth)
    assert client.get(url, headers=a).json()["success"] == 1
    for _ in range(2):
        assert client.post(url + "/execute", headers=a, json=auth).json()["success"] == 2
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(AnnotationEvent)) == 2
        assert db.scalar(select(func.count()).select_from(Label)) == 1
        assert all(db.get(Document, i).folder == "Nhà ở" for i in ids)


def test_rollback(client, batch, monkeypatch, session_factory):
    a, ids, url, _ = batch
    auth = approve(client, batch)
    original = plans.apply_item

    def fail(*args):
        original(*args)
        raise SQLAlchemyError("mock")

    with monkeypatch.context() as m:
        m.setattr(plans, "apply_item", fail)
        assert set(
            client.post(url + "/execute", headers=a, json=auth).json()["results"].values()
        ) == {"failed"}
    with session_factory() as db:
        assert not db.scalar(select(Label))
        assert not db.scalar(select(AnnotationEvent))
        assert not db.get(Document, ids[0]).folder
    assert client.post(url + "/execute", headers=a, json=auth).json()["success"] == 2


def test_retry_one_failed(client, batch, monkeypatch, session_factory):
    a, ids, url, _ = batch
    auth = approve(client, batch)

    def retry(i):
        return client.post(f"{url}/retry/{i}", headers=a, json=auth)

    assert retry(ids[0]).status_code == 409

    def fail(*args):
        raise SQLAlchemyError("simulated")

    with monkeypatch.context() as m:
        m.setattr(plans, "apply_item", fail)
        assert client.post(url + "/execute", headers=a, json=auth).json()["success"] == 0
    assert retry(9999999).status_code == 409
    assert retry(ids[0]).json()["results"] == {str(ids[0]): "done", str(ids[1]): "failed"}
    assert retry(ids[0]).status_code == 409
    assert retry(ids[1]).json()["success"] == 2
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(AnnotationEvent)) == 2


def test_organize_undo(client, batch, make_user, monkeypatch):
    user, ids, _, _ = batch
    other = make_user("another@example.org")

    def folder(i):
        return client.get(f"/api/documents/{i}", headers=user).json()["folder"]

    def move(i, folder):
        assert client.patch(f"/api/documents/{i}", headers=user, json={"folder": folder}).is_success

    move(ids[0], "Ban đầu")
    payload = dict(folder="Mới", label_set_id=1, document_ids=ids)
    assert client.post("/api/plans/organize", headers=other, json=payload).status_code == 404
    draft = client.post("/api/plans/organize", headers=user, json=payload)
    assert draft.status_code == 201, draft.text
    p = draft.json()
    assert [folder(i) for i in ids] == ["Ban đầu", None]
    url = "/api/plans/" + p["id"]
    auth = approve(client, (user, ids, url, dict(version=p["version"], document_ids=ids)))

    def undo(who=user, body=auth):
        return client.post(url + "/undo", headers=who, json=body)

    assert undo().status_code == 409
    result = client.post(url + "/execute", headers=user, json=auth).json()
    assert result["can_undo"] and result["success"] == 2
    assert undo(other).status_code == 404
    assert undo(body={**auth, "key": "0" * 64}).status_code == 409
    with monkeypatch.context() as m:
        m.setattr(plans, "now", lambda: p["expires"])
        assert undo().status_code == 410
    move(ids[1], "Khác")
    assert undo().status_code == 409
    assert [folder(i) for i in ids] == ["Mới", "Khác"]
    move(ids[1], "Mới")
    assert undo().json()["state"] == "undone"
    assert [folder(i) for i in ids] == ["Ban đầu", None]
    assert undo().status_code == 409
    assert client.post(url + "/execute", headers=user, json=auth).status_code == 409


def test_organize_scope(client, batch, make_user, session_factory):
    user, ids, _, _ = batch
    other = make_user("another@example.org")
    upload(client, other, "Hợp đồng thuê nhà 1")
    exact = upload(client, user, "HỢP ĐỒNG  thuê nhà 1")
    url = "/api/documents/organization/1"
    with session_factory() as db:
        db.add_all([Label(name="Chứng từ"), Label(name="Chung tu")])
        db.commit()
    response = client.get(url, headers=user)
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert len(data["documents"]) == 3 and len(data["similar"]) == 1
    assert set(data["groups"][0]) == {*ids, exact}
    assert any(p["exact"] and set(p["ids"]) == {ids[1], exact} for p in data["pairs"])
    assert client.delete(f"/api/documents/{exact}", headers=user).is_success
    assert len(client.get(url, headers=user).json()["documents"]) == 2
    assert client.get(url, headers=other).json()["groups"] == []


def test_organization_bounds():
    from types import SimpleNamespace

    import numpy as np

    from app.services.organization import clusters, similar_labels

    labels = [Label(name="Nhân sự"), Label(name="Tuyển dụng")]
    assert similar_labels(labels, None) == ([], False)
    assert (
        similar_labels(labels, lambda batch: np.array([[1.0, 0.0], [1.0, 0.0]]))[0][0][-1]
        == "Ngữ nghĩa E5"
    )
    assert similar_labels(labels, lambda batch: None) == ([], False)
    rows = [SimpleNamespace(id=i, text="hợp đồng " * 600, size=6100) for i in range(12)]
    groups, pairs = clusters(rows)
    assert sorted(map(len, groups)) == [2, 10]
    assert len(pairs) == 20 and not any(pair["exact"] for pair in pairs)


def test_partial_undo_retains_history(monkeypatch):
    from types import SimpleNamespace

    p = SimpleNamespace(
        id="partial",
        state="partial",
        version="v1",
        confirmed=None,
        expires=15,
        results={"1": "done", "2": "failed"},
        payload={"items": {}},
    )
    monkeypatch.setattr(plans, "now", lambda: 16)
    assert plans.status(p)["state"] == "expired"
    p.state = "undone"
    p.results["1"] = "undone"
    assert plans.status(p)["state"] == "undone"
    assert plans.status(p)["results"]["2"] == "failed"
