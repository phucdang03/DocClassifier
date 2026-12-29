from app.models import DocumentContent, Label
from app.services.discovery import phrases, rank
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations"]
TEXT = "HỢP ĐỒNG THUÊ NHÀ\nTiền đặt cọc được thanh toán. Thời hạn thuê nhà là một năm."


def test_no_evidence():
    assert phrases("123 \n và một là") == []
    assert rank("123 và một", [Label(name="Hóa đơn")]) == []
    assert rank("thuê nhà", [Label(name="Hóa đơn")]) == []


def test_discover_and_confirm(client, case):
    c = case
    doc = upload(client, c.owner, TEXT)
    root = f"/api/documents/{doc}"
    url = root + "/discovery/1"
    before = client.get("/api/labels", headers=c.owner).json()
    for who in [c.admin, c.other]:
        assert client.get(url, headers=who).status_code == 404
    r = client.get(url, headers=c.owner)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    data = r.json()
    assert 1 <= len(data["phrases"]) <= 3
    assert data["phrases"][0]["name"] == "HỢP ĐỒNG THUÊ NHÀ"
    assert all(x["excerpt"] in TEXT for x in data["phrases"])
    assert before == client.get("/api/labels", headers=c.owner).json()
    body = dict(expected_revision=0, version=data["version"], names=["Thuê nhà"])
    assert client.post(url, headers=c.owner, json=body).status_code == 403
    body["new_set"] = "Nhà ở"
    result = client.post(url, headers=c.owner, json=body)
    assert result.status_code == 200, result.text
    sid = result.json()["label_set_id"]
    assert [x["name"] for x in client.get(root + "/labels", headers=c.owner).json()] == ["Thuê nhà"]
    assert client.get(c.root + f"/discovery/{sid}", headers=c.owner).status_code == 200
    other = upload(client, c.other, TEXT)
    assert client.get(f"/api/documents/{other}/discovery/{sid}", headers=c.other).status_code == 404


def test_rank_scope_and_stale(client, case, session_factory):
    c = case
    doc = upload(client, c.owner, TEXT)
    url = f"/api/documents/{doc}/discovery/1"
    with session_factory() as db:
        db.get(Label, c.a).description = "đặt cọc thuê nhà"
        db.get(Label, c.b).is_active = False
        db.get(Label, c.b).name = "Thuê nhà"
        db.get(Label, c.c).name = "Hợp đồng thuê nhà"
        db.commit()
    data = client.get(url, headers=c.owner).json()
    assert [x["label_id"] for x in data["matches"]] == [c.a]
    payload = dict(expected_revision=0, version=data["version"], label_ids=[c.c])
    assert client.post(url, headers=c.owner, json=payload).status_code == 409
    payload["label_ids"] = [c.a]
    assert client.post(url, headers=c.owner, json=payload).status_code == 200
    assert client.post(url, headers=c.owner, json=payload).status_code == 409
    payload.update(expected_revision=1, names=["Không lưu"], new_set="Bộ cũ", label_ids=[])
    with session_factory() as db:
        db.get(DocumentContent, doc).text = TEXT + " nội dung mới"
        db.commit()
    assert client.post(url, headers=c.owner, json=payload).status_code == 409
    assert "Bộ cũ" not in client.get("/api/label-sets", headers=c.owner).text
    assert [
        x["label_id"] for x in client.get(f"/api/documents/{doc}/labels", headers=c.owner).json()
    ] == [c.a]


def test_confirm_atomic_and_preserves_assignments(client, case):
    c = case
    doc = upload(client, c.owner, TEXT)
    root = f"/api/documents/{doc}"
    sid = client.post("/api/label-sets", headers=c.owner, json={"name": "Của tôi"}).json()["id"]
    label = client.post(
        "/api/labels", headers=c.owner, json={"label_set_id": sid, "name": "Tiền đặt cọc"}
    ).json()
    edit = root + f"/labels?label_set_id={sid}"
    client.put(edit, headers=c.owner, json={"label_ids": [label["id"]]})
    url = root + f"/discovery/{sid}"
    data = client.get(url, headers=c.owner).json()
    body = dict(version=data["version"], expected_revision=1, names=["Địa ốc", "địa Ốc"])
    assert client.post(url, headers=c.owner, json=body).status_code == 409
    assert "Địa ốc" not in client.get("/api/labels", headers=c.owner).text
    body["names"] = ["Địa ốc"]
    assert client.post(url, headers=c.owner, json=body).status_code == 200
    assert {x["name"] for x in client.get(edit, headers=c.owner).json()} == {
        "Địa ốc",
        "Tiền đặt cọc",
    }


def test_changed_catalog_requires_new_search(client, case):
    c = case
    doc = upload(client, c.owner, TEXT)
    url = f"/api/documents/{doc}/discovery/1"
    data = client.get(url, headers=c.owner).json()
    client.patch(f"/api/labels/{c.a}", headers=c.admin, json={"name": "Hợp đồng"})
    body = dict(version=data["version"], expected_revision=0, label_ids=[c.a])
    assert client.post(url, headers=c.owner, json=body).status_code == 409
    assert client.get(f"/api/documents/{doc}/labels", headers=c.owner).json() == []


def test_tc19_header_only_at_start():
    for header in [
        "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM\n",
        "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc\n",
        "Độc lập – Tự do – Hạnh phúc\r\n",
    ]:
        assert phrases(header + TEXT) == phrases(TEXT)
    assert any("độc lập" in p["name"] for p in phrases("Bài viết\nQuyền độc lập dân tộc"))


def test_tc19_destination(client, case, session_factory):
    c = case
    doc = upload(client, c.owner, TEXT)
    root = f"/api/documents/{doc}"
    url = root + "/discovery/1"
    sid = client.post("/api/label-sets", headers=c.owner, json={"name": "Nhà ở"}).json()["id"]
    foreign = client.post("/api/label-sets", headers=c.other, json={"name": "Riêng"}).json()["id"]
    target = client.get(root + f"/discovery/{sid}", headers=c.owner).json()
    dest = dict(id=sid, version=target["version"], revision=target["revision"])
    source = client.get(url, headers=c.owner).json()
    body = dict(expected_revision=0, version=source["version"], names=["Thuê nhà"])

    def save(**changes):
        return client.post(url, headers=c.owner, json=dict(body, destination=dest | changes))

    assert save(id=foreign).status_code == 404
    assert save(id=c.sid).status_code == 403
    assert save(revision=1).status_code == 409
    assert save(version="0" * 64).status_code == 409
    with session_factory() as db:
        db.get(DocumentContent, doc).text = TEXT + " mới"
        db.commit()
    assert save().status_code == 409
    assert not client.get(root + "/labels", headers=c.owner).json()
    with session_factory() as db:
        db.get(DocumentContent, doc).text = TEXT
        db.commit()
    assert save().json() == {"label_set_id": sid}
    assert save().status_code == 409
    labels = client.get(root + "/labels", headers=c.owner).json()
    assert [(x["label_set_id"], x["name"]) for x in labels] == [(sid, "Thuê nhà")]


def test_personal_suggestions(client, case, session_factory):
    c = case
    target = upload(client, c.owner, TEXT)
    url = f"/api/documents/{target}/discovery/1/adaptive"
    for headers in (c.other, c.admin):
        assert client.get(url + "?history=true", headers=headers).status_code == 404

    def get():
        r = client.get(url + "?history=true", headers=c.owner)
        assert r.headers["cache-control"] == "no-store"
        return r.json()

    def save(doc, who, rev, label):
        r = client.put(
            f"/api/documents/{doc}/labels?label_set_id=1",
            headers=who,
            json=dict(expected_revision=rev, label_ids=[label]),
        )
        assert r.status_code == 200, r.text

    save(upload(client, c.other, TEXT), c.other, 0, c.b)
    save(target, c.owner, 0, c.b)
    assert get()["examples"] == 0
    prior = upload(client, c.owner, TEXT + " privateword")
    save(prior, c.owner, 0, c.a)
    assert client.get(url, headers=c.owner).json()["matches"] == []
    result = get()
    assert "privateword" not in str(result)
    assert result["revision"] == 1 and result["examples"] == 1
    assert result["matches"][0]["label_id"] == c.a
    assert result["matches"][0]["evidence"][0]["source"] == "history"
    save(prior, c.owner, 1, c.b)
    assert [m["label_id"] for m in get()["matches"]] == [c.b]
    with session_factory() as db:
        db.get(Label, c.b).is_active = False
        db.commit()
    assert get()["examples"] == 0
    with session_factory() as db:
        db.get(Label, c.b).is_active = True
        db.commit()
    assert client.delete(f"/api/documents/{prior}", headers=c.owner).is_success
    assert get()["examples"] == 0


def test_adaptive_encoder(client, case):
    import numpy as np

    doc = upload(client, case.owner, "Drama")
    url = f"/api/documents/{doc}/discovery/1/adaptive"

    def embed(batch):
        return np.array([[0, 1] if "History" in t else [1, 0] for t in batch])

    client.app.state.encoder = embed
    matches = client.get(url, headers=case.owner).json()["matches"]
    assert len(matches) == 1
    assert [item["source"] for item in matches[0]["evidence"]] == ["keyword", "semantic"]
    client.app.state.encoder = lambda _: None
    data = client.get(url, headers=case.owner).json()
    assert "encoder_error" in data["unavailable"]
    assert data["matches"][0]["label_id"] == case.a


def test_weak_partial_does_not_displace_evidence():
    from app.models import LabelSet
    from app.services.adaptive import suggest

    group = LabelSet(owner_id=1)
    labels = [Label(id=1, name="Tài chính"), Label(id=2, name="Tài liệu")]

    def predict(text, examples=None):
        return suggest(None, group, text, labels, None, examples)["matches"]

    assert [hit["label_id"] for hit in predict("Tài chính")] == [1]
    weak = predict("Tài sản")
    assert len(weak) == 1 and weak[0]["evidence"][0]["partial"]
    assert [hit["label_id"] for hit in predict("Tài sản", [("Tài sản", [2])])] == [2]
    assert predict("và một là", [("và một là", [1])]) == []
