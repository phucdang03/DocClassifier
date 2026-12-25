from hashlib import sha256

import numpy as np
import pytest
from sqlalchemy import func, select

from app.models import Chunk, DocumentContent
from app.services import e5, semantic
from tests.test_document_labels import upload


def fake(batch):
    rows = np.zeros((len(batch), 384))
    for i, text in enumerate(batch):
        rows[i, int("thuê" in text or "trọ" in text)] = 1
    return rows


@pytest.fixture
def indexed(client, session_factory, monkeypatch):
    with session_factory() as db:
        if db.get_bind().dialect.name == "postgresql":
            assert semantic.distance_available(db)
    monkeypatch.setattr(client.app.state, "encoder", fake)

    def run():
        return semantic.step(session_factory, fake)

    return run


def search(client, who, mode="hybrid"):
    r = client.post("/api/semantic", headers=who, json=dict(query="phòng trọ", mode=mode))
    assert r.status_code == 200, r.text
    return r.json()


def test_disabled(client, make_user):
    who = make_user()
    assert client.get("/api/semantic", headers=who).json() == {"enabled": False}
    assert client.post("/api/semantic", headers=who, json={"query": "sổ"}).status_code == 503


def test_owner_trash_restore(client, make_user, indexed, monkeypatch):
    a, b = make_user(), make_user("b@example.com")
    text = "Hợp đồng thuê căn hộ"
    doc = upload(client, a, text)
    other = upload(client, b, text)
    assert indexed() and indexed() and not indexed()
    for mode in ("hybrid", "e5"):
        assert [r["document_id"] for r in search(client, a, mode)] == [doc]
        assert [r["document_id"] for r in search(client, b, mode)] == [other]
    url = f"/api/documents/{doc}"
    assert client.delete(url, headers=a).status_code == 204
    assert search(client, a) == []
    assert len(search(client, b)) == 1
    assert client.post(url + "/restore", headers=a).is_success
    assert search(client, a)[0]["excerpt"] == text
    monkeypatch.setattr(e5, "MODEL", "replacement")
    assert search(client, a) == []
    assert indexed()
    assert len(search(client, a)) == 1


def test_revision(client, make_user, indexed, session_factory):
    a = make_user()
    text = "Hợp đồng thuê nhà"
    doc = upload(client, a, text)
    with session_factory() as db:
        db.get(DocumentContent, doc).meta = {"ocr_pages": [1], "page_starts": [[0, 1]]}
        db.commit()
    assert indexed() and not indexed()
    before = search(client, a)
    assert len(before) == 1 and before[0]["page"] == 1
    new = "Hợp đồng thuê xe"
    r = client.patch(
        f"/api/documents/{doc}/content",
        headers=a,
        json=dict(text=new, expected_revision=before[0]["text_revision"]),
    )
    assert r.is_success, r.text
    assert search(client, a) == []
    assert indexed() and not indexed()
    after = search(client, a)
    assert after[0]["excerpt"] == new and after[0]["page"] is None
    assert after[0]["text_revision"] == sha256(new.encode()).hexdigest()
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Chunk)) == 1


def test_partial_batches(client, make_user, indexed, monkeypatch):
    a = make_user()
    upload(client, a, "thuê " * 200)
    monkeypatch.setattr(semantic, "BATCH", 1)
    assert indexed()
    assert not search(client, a)
    assert indexed() and indexed() and not indexed()
    assert client.get("/api/semantic", headers=a).json() == dict(enabled=True, total=1, ready=1)
    assert len(search(client, a)) == 1


def test_pages():
    assert list(semantic.spans("abc\n\nxyz", [[0, 1], [5, 3]])) == [(0, 3, 1), (5, 8, 3)]


def test_inflight_text_changed(client, make_user, indexed, session_factory):
    a = make_user()
    doc = upload(client, a, "thuê nhà")

    def change(batch):
        with session_factory() as db:
            db.get(DocumentContent, doc).text = "Sửa nội dung khi đang xử lý"
            db.commit()
        return fake(batch)

    assert semantic.step(session_factory, change)
    assert not search(client, a)
    assert indexed() and not indexed()
    assert not search(client, a)
