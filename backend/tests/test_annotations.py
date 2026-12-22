from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.core.security import create_access_token
from app.models import AnnotationEvent, Document, DocumentAnnotation, Label, LabelSet, User
from tests.test_document_labels import upload
from tests.test_import_cmu import run, write_dataset


@pytest.fixture
def case(client, session_factory):
    with session_factory() as db:
        users = [
            User(email=f"{name}@example.org", password_hash="unused", role=role)
            for name, role in (
                ("owner", "user"),
                ("other", "user"),
                ("staff", "admin"),
                ("admin", "admin"),
            )
        ]
        second = LabelSet(name="Films")
        db.add_all([*users, second])
        db.flush()
        labels = [
            Label(name="Drama"),
            Label(name="History"),
            Label(name="Drama", label_set_id=second.id),
        ]
        db.add_all(labels)
        db.commit()
    headers = [{"Authorization": "Bearer " + create_access_token(str(u.id))} for u in users]
    doc = upload(client, headers[0])
    root = f"/api/documents/{doc}"
    return SimpleNamespace(
        doc=doc,
        root=root,
        path=root + "/annotations/1",
        edit=root + "/labels?label_set_id=1",
        owner=headers[0],
        other=headers[1],
        staff=headers[2],
        admin=headers[3],
        a=labels[0].id,
        b=labels[1].id,
        c=labels[2].id,
        sid=second.id,
    )


def edit(client, c, ids, rev=None):
    data = {"label_ids": ids}
    if rev is not None:
        data["expected_revision"] = rev
    return client.put(c.edit, headers=c.owner, json=data)


def act(client, c, action, revision, who=None, code=200, **data):
    if action == "submit":
        data["share_for_training"] = True
    r = client.post(
        c.path + "/" + action, headers=who or c.owner, json={"expected_revision": revision, **data}
    )
    assert r.status_code == code, r.text
    return r.json()


def test_lifecycle_and_audit(client, case):
    c = case
    assert client.get(c.path, headers=c.owner).json()["status"] == "pending"
    assert act(client, c, "start", 0)["status"] == "in_progress"
    assert edit(client, c, [c.a], 1).json()[0]["source"] == "manual"
    assert edit(client, c, [c.a, c.a], 2).status_code == 200
    assert act(client, c, "submit", 2)["status"] == "completed"
    act(client, c, "review", 3, c.staff, 422, decision="reject", note="  ")
    rejected = act(client, c, "review", 3, c.staff, decision="reject", note="Thiếu nhãn")
    assert rejected["status"] == "rejected"
    assert client.get(c.path, headers=c.owner).json()["review_note"] == "Thiếu nhãn"
    assert edit(client, c, [c.b], 4).status_code == 200
    assert act(client, c, "submit", 5)["reviewed_by"] is None
    approved = act(client, c, "review", 6, c.staff, decision="approve")
    assert approved["status"] == "approved"
    approved = client.get(c.path, headers=c.owner).json()
    assert approved["reviewed_at"]
    assert approved["reviewed_by"] != approved["completed_by"]
    history = client.get(c.path + "/history", headers=c.owner).json()
    assert history["total"] == 7
    assert [e["action"] for e in reversed(history["items"])] == [
        "started",
        "labels_changed",
        "submitted",
        "rejected",
        "labels_changed",
        "submitted",
        "approved",
    ]
    assert history["items"][3]["note"] == "Thiếu nhãn"
    assert history["items"][3]["labels"][0]["name"] == "Drama"
    assert history["items"][0]["labels"][0]["name"] == "History"
    page = client.get(c.path + "/history?limit=1&offset=1", headers=c.owner).json()
    assert page["total"] == 7 and page["items"][0]["revision"] == 6


def test_explicit_empty_and_pending(client, case):
    c = case
    upload(client, c.owner, "unread")
    act(client, c, "submit", 0, code=422)
    assert act(client, c, "submit", 0, confirm_empty=True)["confirmed_empty"]
    act(client, c, "review", 1, c.staff, decision="approve")
    counts = client.get("/api/annotations/stats?label_set_id=1", headers=c.owner).json()
    assert counts == dict(
        label_set_id=1,
        total=2,
        approved=1,
        approved_empty=1,
        labeled=0,
        pending=1,
        completed=0,
        in_progress=0,
        rejected=0,
    )
    assert (
        client.get(f"/api/annotations/stats?label_set_id={c.sid}", headers=c.owner).json()[
            "pending"
        ]
        == 2
    )
    act(client, c, "reopen", 2, c.owner, note="Kiểm tra lại")
    assert edit(client, c, [c.a], 3).status_code == 200
    act(client, c, "submit", 4, code=422, confirm_empty=True)


def test_editing_a_pending_or_approved_copy_keeps_the_original_submission(client, case):
    c = case
    url = c.root + "/labels"
    assert client.put(url, json={"label_ids": [c.a, c.c]}, headers=c.owner).status_code == 200
    act(client, c, "submit", 1)
    assert edit(client, c, [c.b], 2).status_code == 200
    assert edit(client, c, [], 2).status_code == 409
    assert {x["label_id"] for x in client.get(url, headers=c.owner).json()} == {c.b, c.c}
    detail = client.get(f"/api/reviews/{c.doc}?label_set_id=1", headers=c.staff).json()
    assert detail["labels"] == ["Drama"] and detail["revision"] == 2
    stats = "/api/annotations/stats?label_set_id=1"
    assert client.get(stats, headers=c.owner).json()["completed"] == 1
    assert act(client, c, "review", 2, c.staff, decision="approve")["status"] == "approved"
    current = client.get(c.path, headers=c.owner).json()
    assert current["revision"] == 4 and current["labels"][0]["label_id"] == c.b
    assert current["contribution"] == dict(revision=2, status="approved", labels=["Drama"])
    assert client.get(stats, headers=c.owner).json()["approved"] == 1
    assert edit(client, c, [], 4).status_code == 200
    assert client.put(url, json={"label_ids": [999]}, headers=c.owner).status_code == 422
    assert [x["label_id"] for x in client.get(url, headers=c.owner).json()] == [c.c]
    act(client, c, "submit", 5, code=409, confirm_empty=True)
    act(client, c, "withdraw", 5, c.admin, 404)
    act(client, c, "withdraw", 5, c.owner)
    assert client.get(stats, headers=c.owner).json()["approved"] == 0
    assert client.get(c.path, headers=c.owner).json()["revision"] == 6


def test_permissions_self_review_and_stale_requests(client, case):
    c = case
    assert client.get(c.path).status_code == 401
    for suffix in ("", "/history"):
        assert client.get(c.path + suffix, headers=c.other).status_code == 404
    act(client, c, "submit", 0, c.other, 404, confirm_empty=True)
    act(client, c, "review", 0, c.staff, 404, decision="approve")
    assert client.put(c.edit, json={"label_ids": [c.a]}, headers=c.staff).status_code == 404
    assert edit(client, c, [c.a], 0).status_code == 200
    assert edit(client, c, [c.b], 0).status_code == 409
    act(client, c, "submit", 0, code=409)
    act(client, c, "submit", 1, c.admin, 404)
    act(client, c, "submit", 1)
    act(client, c, "review", 2, c.owner, 403, decision="approve")
    act(client, c, "reopen", 2, c.owner, note="Lỗi")
    act(client, c, "submit", 3)
    act(client, c, "review", 2, c.admin, 409, decision="approve")
    act(client, c, "review", 4, c.admin, decision="approve")
    act(client, c, "review", 4, c.admin, 404, decision="reject", note="stale")
    assert client.get(c.path, headers=c.owner).json()["status"] == "approved"


def test_queue_filter_ownership_and_failed_documents(client, case):
    c = case
    upload(client, c.other, "two")
    broken = client.post(
        "/api/documents", headers=c.owner, files={"file": ("a.pdf", b"%PDF-broken")}
    ).json()["id"]
    assert (
        client.post(
            f"/api/documents/{broken}/annotations/1/start",
            headers=c.owner,
            json={"expected_revision": 0},
        ).status_code
        == 409
    )
    act(client, c, "submit", 0, confirm_empty=True)
    url = "/api/annotations?label_set_id=1"
    assert client.get(url, headers=c.owner).json()["total"] == 1
    assert client.get(url + "&status=completed", headers=c.other).json()["total"] == 0
    assert client.get(url + "&status=completed", headers=c.staff).json()["items"] == []
    q = client.get(url + "&limit=1", headers=c.owner).json()
    assert len(q["items"]) == 1 and q["total"] == 1
    assert (
        client.get("/api/annotations/stats?label_set_id=1", headers=c.other).json()["completed"]
        == 0
    )
    assert client.get(url + "&status=oops", headers=c.owner).status_code == 422
    assert client.get("/api/annotations?label_set_id=999", headers=c.staff).status_code == 404


def admin_owned_case(client, case):
    c = case
    c.owner = c.admin
    doc_id = upload(client, c.owner)
    c.root = f"/api/documents/{doc_id}"
    c.edit = c.root + "/labels?label_set_id=1"
    c.path = c.root + "/annotations/1"
    return c


def test_taxonomy_changes_and_document_deletion(client, case, session_factory):
    c = admin_owned_case(client, case)
    assert edit(client, c, [c.a]).status_code == 200
    assert (
        client.patch(f"/api/labels/{c.a}", headers=c.admin, json={"name": "Updated"}).status_code
        == 200
    )
    assert client.delete(f"/api/labels/{c.a}?force=true", headers=c.admin).status_code == 204
    logs = client.get(c.path + "/history", headers=c.owner).json()["items"]
    assert [log["action"] for log in logs] == ["label_removed", "label_renamed", "labels_changed"]
    assert not logs[0]["labels"] and logs[1]["labels"][0]["name"] == "Updated"
    assert logs[2]["labels"][0]["name"] == "Drama"
    assert client.delete(c.root, headers=c.owner).status_code == 204
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(AnnotationEvent)) == 3
    assert client.delete(c.root + "/purge?confirm=true", headers=c.owner).status_code == 200
    with session_factory() as db:
        for model in (AnnotationEvent, DocumentAnnotation):
            assert not db.scalar(select(func.count()).select_from(model))


def test_imported_labels_are_drafts(client, case, tmp_path, session_factory):
    c = case
    src = write_dataset(tmp_path / "cmu")
    assert (
        run(
            src,
            session_factory,
            "--label-set-id",
            str(c.sid),
            "--include-unlabeled",
            owner="owner@example.org",
        )
        == 0
    )
    with session_factory() as db:
        doc = db.scalar(select(Document.id).where(Document.filename == "Love Story.txt"))
        empty = db.scalar(select(Document.id).where(Document.filename == "No Genre Tagged.txt"))
    path = f"/api/documents/{doc}/annotations/{c.sid}"
    info = client.get(path, headers=c.owner).json()
    assert info["status"] == "in_progress" and info["annotated_by"] is None
    assert {x["source"] for x in info["labels"]} == {"imported"}
    assert client.get(path + "/history", headers=c.owner).json()["items"][0]["action"] == "imported"
    assert (
        client.get(f"/api/documents/{empty}/annotations/{c.sid}", headers=c.owner).json()["status"]
        == "pending"
    )


def test_role_constraint(session_factory):
    from sqlalchemy.exc import IntegrityError

    with session_factory() as db:
        db.add(User(email="invalid@example.org", password_hash="unused", role="reviewer"))
        with pytest.raises(IntegrityError):
            db.flush()


def test_owner_and_admin_submission_boundaries(client, case):
    c = case
    act(client, c, "start", 0)
    act(client, c, "start", 1, code=409)
    act(client, c, "submit", 1, confirm_empty=True)
    act(client, c, "review", 2, c.staff, decision="reject", note="Đọc lại")
    act(client, c, "start", 3)
    assert edit(client, c, [c.a], 4).status_code == 200
    act(client, c, "submit", 5)
    act(client, c, "review", 6, c.staff, decision="approve")
    assert client.get(c.path + "/history", headers=c.owner).json()["total"] == 7
    assert (
        client.get("/api/annotations/stats?label_set_id=1", headers=c.staff).json()[
            "approved_empty"
        ]
        == 0
    )


def test_rollback_across_multiple_documents_when_one_locked(client, case):
    c = admin_owned_case(client, case)
    second = upload(client, c.owner, "second")
    assert edit(client, c, [c.a]).status_code == 200
    assert (
        client.put(
            f"/api/documents/{second}/labels", headers=c.owner, json={"label_ids": [c.a]}
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/documents/{second}/annotations/1/submit",
            headers=c.owner,
            json={"expected_revision": 1, "share_for_training": True},
        ).status_code
        == 200
    )
    assert client.delete(f"/api/labels/{c.a}?force=true", headers=c.admin).status_code == 409
    assert client.get(c.path + "/history", headers=c.owner).json()["total"] == 1
    assert client.get(c.path, headers=c.owner).json()["labels"][0]["label_id"] == c.a


def test_tc19_progress_counts_documents_once(client, case):
    c = case

    def progress(sid=1, user=c.owner):
        data = client.get(f"/api/annotations/stats?label_set_id={sid}", headers=user).json()
        return data["labeled"], data["total"]

    assert progress(user=c.other) == (0, 0)
    for doc in [c.doc, upload(client, c.owner, "a"), upload(client, c.owner, "b")]:
        response = client.put(
            f"/api/documents/{doc}/labels?label_set_id=1",
            headers=c.owner,
            json={"label_ids": [c.a, c.b], "expected_revision": 0},
        )
        assert response.status_code == 200, response.text
    assert progress() == (3, 3)
    assert edit(client, c, [c.a], 1).is_success
    assert progress() == (3, 3)
    assert edit(client, c, [], 2).is_success
    assert progress() == (2, 3)
    assert client.delete(c.root, headers=c.owner).status_code == 204
    assert progress() == (2, 2)
    assert progress(c.sid) == (0, 2)
