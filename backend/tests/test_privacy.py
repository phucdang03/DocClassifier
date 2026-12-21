"""Sprint 11. A's vault must be invisible to B and to account administrators."""

from sqlalchemy import select

from app.models import AnnotationEvent, DatasetVersion, Document, DocumentContent
from app.services.documents import absolute_path
from tests.test_annotations import act, edit
from tests.test_datasets import create
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]


def test_private_document_and_file(client, case, session_factory):
    c = case
    with session_factory() as db:
        path = absolute_path(db.get(Document, c.doc))
    original = path.read_bytes()
    content = client.get(c.root + "/content", headers=c.owner).json()
    assert original.decode() == content["text"]
    for who in (c.other, c.admin):
        assert client.get(c.root, headers=who).status_code == 404
        assert client.get(c.root + "/content", headers=who).status_code == 404
        assert client.post(c.root + "/reextract", headers=who).status_code == 404
        assert client.delete(c.root, headers=who).status_code == 404
    assert client.get(c.root, headers=c.owner).status_code == 200
    assert client.get(c.root + "/content", headers=c.owner).json() == content
    assert path.read_bytes() == original


def test_no_indirect_access(client, case):
    c = case
    assert edit(client, c, [c.a]).status_code == 200
    for who in (c.other, c.admin):
        for path in (
            c.edit,
            c.path,
            c.path + "/history",
            c.root + "/predictions",
            c.root + "/predictions/1",
            c.root + "/predictions/1/feedback",
        ):
            assert client.get(path, headers=who).status_code == 404
        assert client.put(c.edit, headers=who, json={"label_ids": []}).status_code == 404
        assert (
            client.post(c.root + "/predictions", headers=who, json={"label_set_id": 1}).status_code
            == 404
        )
        assert (
            client.post(c.path + "/start", headers=who, json={"expected_revision": 1}).status_code
            == 404
        )
        for path in (
            "documents",
            f"documents?label_id={c.a}&search=a",
            "annotations?label_set_id=1",
            "annotations/stats?label_set_id=1",
        ):
            data = client.get("/api/" + path, headers=who).json()
            assert data["total"] == 0 and not data.get("items")
        assert not any(
            d["count"] for d in client.get("/api/documents/activity", headers=who).json()
        )
    stats = client.get("/api/labels/stats", headers=c.admin).json()
    assert stats["total_extracted_documents"] == stats["unlabeled_documents"] == 0
    assert not any(label["labeled_documents"] for label in stats["labels"])
    url = f"/api/labels/{c.a}"
    assert client.patch(url, headers=c.admin, json={"name": "Another"}).status_code == 409
    assert client.delete(url + "?force=true", headers=c.admin).status_code == 409
    assert client.get(c.path, headers=c.owner).json()["revision"] == 1


def test_review_is_limited_to_the_shared_revision(client, case, session_factory):
    c = case
    assert edit(client, c, [c.a]).status_code == 200
    queue = "/api/reviews?label_set_id=1"
    detail = f"/api/reviews/{c.doc}?label_set_id=1"
    assert client.get(queue, headers=c.admin).json() == []
    for opts in ({}, {"share_for_training": False}, {"share_for_training": 1}):
        assert (
            client.post(
                c.path + "/submit", headers=c.owner, json={"expected_revision": 1, **opts}
            ).status_code
            == 422
        )
    assert client.get(detail, headers=c.admin).status_code == 404
    act(client, c, "submit", 1)
    assert client.get(queue, headers=c.other).status_code == 403
    assert client.get(detail, headers=c.other).status_code == 403
    assert client.get(queue, headers=c.admin).json() == [{"document_id": c.doc, "revision": 2}]
    assert client.get(detail, headers=c.admin).json() == dict(
        document_id=c.doc, revision=2, text="nội dung", labels=["Drama"]
    )
    assert (
        client.get(f"/api/reviews/{c.doc}?label_set_id={c.sid}", headers=c.admin).status_code == 404
    )
    for path in (c.root, c.root + "/content", c.path, c.path + "/history"):
        assert client.get(path, headers=c.admin).status_code == 404
    act(client, c, "reopen", 2, note="Sửa bản gửi")
    assert client.get(detail, headers=c.admin).status_code == 404
    act(client, c, "review", 2, c.admin, 404, decision="approve")
    act(client, c, "submit", 3)
    with session_factory() as db:
        db.get(DocumentContent, c.doc).text = "private replacement"
        db.commit()
    denied = client.get(detail, headers=c.admin)
    assert denied.status_code == 409 and "private replacement" not in denied.text
    act(client, c, "review", 4, c.admin, 409, decision="approve")


def test_admin_must_use_an_independent_admin(client, case):
    c = case
    doc = upload(client, c.admin)
    path = f"/api/documents/{doc}/annotations/1"
    assert (
        client.post(
            path + "/submit",
            headers=c.admin,
            json=dict(expected_revision=0, share_for_training=True, confirm_empty=True),
        ).status_code
        == 200
    )
    decision = dict(expected_revision=1, decision="approve")
    assert client.get("/api/reviews?label_set_id=1", headers=c.admin).json() == []
    assert client.post(path + "/review", headers=c.admin, json=decision).status_code == 404
    assert client.post(path + "/review", headers=c.staff, json=decision).status_code == 200


def test_old_submissions_cannot_be_reviewed_or_reused(client, case, session_factory):
    c = case
    assert edit(client, c, [c.a]).status_code == 200
    act(client, c, "submit", 1)

    def legacy(revision):
        with session_factory() as db:
            db.get(AnnotationEvent, (c.doc, 1, revision)).shared_text_sha256 = None
            db.commit()

    legacy(2)
    assert client.get("/api/reviews?label_set_id=1", headers=c.staff).json() == []
    act(client, c, "review", 2, c.staff, 404, decision="approve")
    act(client, c, "reopen", 2, note="Gửi lại")
    act(client, c, "submit", 3)
    act(client, c, "review", 4, c.staff, decision="approve")
    legacy(4)
    versions = create(client, c)
    assert client.post(versions, headers=c.admin, json={}).status_code == 409
    assert client.get(c.path + "/history", headers=c.owner).json()["total"] == 5


def test_legacy_snapshots_and_model_counts_are_not_exposed(
    client, case, draft, pair, session_factory
):
    c = case
    with session_factory() as db:
        version = db.scalar(select(DatasetVersion))
        version.source_verified = False
        db.commit()
    assert client.get(draft.rsplit("/", 1)[0], headers=c.admin).json() == []
    for suffix in ("", "/items", "/export"):
        assert client.get(draft + suffix, headers=c.admin).status_code == 404
    for suffix in ("/train", "/freeze"):
        assert client.post(draft + suffix, headers=c.admin, json={}).status_code == 404
    assert client.delete(draft, headers=c.admin).status_code == 404
    assert client.get("/api/models", headers=c.admin).json() == []
    model = f"/api/models/{pair[0]}"
    assert client.get(model, headers=c.admin).status_code == 404
    assert client.post(model + "/retrain", headers=c.admin, json={}).status_code == 404
    assert client.get(c.root + "/content", headers=c.owner).json()["text"] == "nội dung"
