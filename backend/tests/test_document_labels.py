import pytest

from app.models import DocumentLabel
from tests import samples


@pytest.fixture()
def user(make_user):
    return make_user("user@example.com")


@pytest.fixture()
def other(make_user):
    return make_user("other@example.com")


@pytest.fixture()
def admin(make_user):
    return make_user("admin@example.com", role="admin")


@pytest.fixture()
def labels(client, admin):
    """Tạo 3 label: Romance, Drama (bật) và Comedy (đã tắt)."""
    ids = {}
    for name, active in [("Romance", True), ("Drama", True), ("Comedy", False)]:
        r = client.post("/api/labels", json={"name": name, "is_active": active}, headers=admin)
        ids[name] = r.json()["id"]
    return ids


def upload(client, headers, text="nội dung"):
    r = client.post(
        "/api/documents",
        files={"file": ("a.txt", text.encode(), "text/plain")},
        headers=headers,
    )
    assert r.status_code == 201
    return r.json()["id"]


def put_labels(client, headers, doc_id, ids):
    return client.put(f"/api/documents/{doc_id}/labels", json={"label_ids": ids}, headers=headers)


def names(resp):
    return [label["name"] for label in resp.json()]


def my_id(client, headers):
    return client.get("/api/auth/me", headers=headers).json()["id"]


# ---------------------------------------------------------------- gán / thay thế


def test_requires_login(client):
    assert client.get("/api/documents/1/labels").status_code == 401
    assert client.put("/api/documents/1/labels", json={"label_ids": []}).status_code == 401


def test_set_and_get_labels(client, user, labels):
    doc = upload(client, user)
    assert client.get(f"/api/documents/{doc}/labels", headers=user).json() == []

    r = put_labels(client, user, doc, [labels["Romance"], labels["Drama"]])
    assert r.status_code == 200
    assert names(r) == ["Drama", "Romance"]  # sắp xếp theo tên
    assert r.json()[0]["labeled_by"] == my_id(client, user)
    assert names(client.get(f"/api/documents/{doc}/labels", headers=user)) == ["Drama", "Romance"]


def test_document_out_includes_labels(client, user, labels):
    doc = upload(client, user)
    put_labels(client, user, doc, [labels["Romance"]])
    body = client.get(f"/api/documents/{doc}", headers=user).json()
    assert body["labels"] == [{"id": labels["Romance"], "name": "Romance", "label_set_id": 1}]
    listed = client.get("/api/documents", headers=user).json()["items"][0]
    assert listed["labels"] == body["labels"]


def test_put_replaces_whole_set(client, user, labels):
    doc = upload(client, user)
    put_labels(client, user, doc, [labels["Romance"], labels["Drama"]])
    assert names(put_labels(client, user, doc, [labels["Drama"]])) == ["Drama"]
    assert put_labels(client, user, doc, []).json() == []
    assert client.get(f"/api/documents/{doc}", headers=user).json()["labels"] == []


def test_put_is_idempotent_and_dedupes(client, user, labels):
    doc = upload(client, user)
    first = put_labels(client, user, doc, [labels["Romance"], labels["Romance"]]).json()
    second = put_labels(client, user, doc, [labels["Romance"]]).json()
    assert len(first) == 1
    assert first == second  # kể cả labeled_at không đổi


def test_unchanged_labels_keep_original_labeler(client, user, admin, labels, session_factory):
    doc = upload(client, user)
    put_labels(client, user, doc, [labels["Romance"]])
    # A legacy link could have been assigned by an administrator before 0012.
    previous = my_id(client, admin)
    with session_factory() as db:
        db.get(DocumentLabel, (doc, labels["Romance"])).labeled_by = previous
        db.commit()
    r = put_labels(client, user, doc, [labels["Romance"], labels["Drama"]]).json()
    by_name = {label["name"]: label["labeled_by"] for label in r}
    assert by_name["Romance"] == previous
    assert by_name["Drama"] == my_id(client, user)


# ---------------------------------------------------------------- kiểm tra đầu vào


def test_unknown_label_is_rejected_atomically(client, user, labels):
    doc = upload(client, user)
    put_labels(client, user, doc, [labels["Romance"]])
    r = put_labels(client, user, doc, [labels["Drama"], 99999])
    assert r.status_code == 422
    assert "99999" in r.json()["detail"]
    # không thay đổi gì: vẫn là Romance, Drama không được gán dở
    assert names(client.get(f"/api/documents/{doc}/labels", headers=user)) == ["Romance"]


def test_disabled_label_cannot_be_newly_assigned_but_can_be_kept(client, user, admin, labels):
    doc = upload(client, user)
    r = put_labels(client, user, doc, [labels["Comedy"]])
    assert r.status_code == 422  # Comedy đang tắt

    put_labels(client, user, doc, [labels["Romance"]])
    client.patch(f"/api/labels/{labels['Romance']}", json={"is_active": False}, headers=admin)
    # tắt label không làm mất nhãn đã gán, và gửi lại danh sách có nó vẫn hợp lệ
    assert names(client.get(f"/api/documents/{doc}/labels", headers=user)) == ["Romance"]
    r = put_labels(client, user, doc, [labels["Romance"], labels["Drama"]])
    assert r.status_code == 200 and names(r) == ["Drama", "Romance"]


@pytest.mark.parametrize("bad", [[0], [-1], ["abc"], list(range(1, 202))])
def test_invalid_payload(client, user, bad):
    doc = upload(client, user)
    assert put_labels(client, user, doc, bad).status_code == 422


# ---------------------------------------------------------------- quyền


def test_other_user_cannot_see_or_label(client, user, other, labels):
    doc = upload(client, user)
    assert client.get(f"/api/documents/{doc}/labels", headers=other).status_code == 404
    assert put_labels(client, other, doc, [labels["Romance"]]).status_code == 404
    assert put_labels(client, user, doc, [labels["Romance"]]).status_code == 200


def test_admin_cannot_label_another_users_document(client, user, make_user, labels):
    admin = make_user("rev@example.com", role="admin")
    doc = upload(client, user)
    assert put_labels(client, admin, doc, [labels["Drama"]]).status_code == 404


# ---------------------------------------------------------------- lọc danh sách


def test_list_filters_by_label_and_labeled(client, user, labels):
    a, b, c = (upload(client, user, t) for t in ("a", "b", "c"))
    put_labels(client, user, a, [labels["Romance"], labels["Drama"]])
    put_labels(client, user, b, [labels["Drama"]])

    def ids(query):
        return {
            d["id"] for d in client.get(f"/api/documents?{query}", headers=user).json()["items"]
        }

    assert ids(f"label_id={labels['Drama']}") == {a, b}
    assert ids(f"label_id={labels['Romance']}") == {a}
    assert ids("labeled=true") == {a, b}
    assert ids("labeled=false") == {c}
    assert ids(f"labeled=false&label_id={labels['Drama']}") == set()
    total = client.get("/api/documents?labeled=false", headers=user).json()["total"]
    assert total == 1


# ---------------------------------------------------------------- xóa label / tài liệu


def test_deleting_label_in_use_requires_force(client, admin, labels):
    d1, d2 = upload(client, admin, "một"), upload(client, admin, "hai")
    for d in (d1, d2):
        put_labels(client, admin, d, [labels["Romance"], labels["Drama"]])

    r = client.delete(f"/api/labels/{labels['Romance']}", headers=admin)
    assert r.status_code == 409
    assert "force=true" in r.json()["detail"]
    assert len(client.get(f"/api/documents/{d1}/labels", headers=admin).json()) == 2  # còn nguyên

    assert (
        client.delete(f"/api/labels/{labels['Romance']}?force=true", headers=admin).status_code
        == 204
    )
    assert names(client.get(f"/api/documents/{d1}/labels", headers=admin)) == ["Drama"]


def test_deleting_unused_label_needs_no_force(client, admin, labels):
    assert client.delete(f"/api/labels/{labels['Drama']}", headers=admin).status_code == 204


def test_deleting_document_removes_its_labels(client, user, admin, labels):
    doc = upload(client, user)
    put_labels(client, user, doc, [labels["Romance"]])
    client.delete(f"/api/documents/{doc}", headers=user)
    stats = client.get("/api/labels/stats", headers=admin).json()
    assert {label["name"]: label["labeled_documents"] for label in stats["labels"]}["Romance"] == 0


# ---------------------------------------------------------------- thống kê


def test_stats(client, admin, labels):
    a, b = upload(client, admin, "a"), upload(client, admin, "b")
    upload(client, admin, "c")  # chưa gán nhãn
    put_labels(client, admin, a, [labels["Romance"], labels["Drama"]])
    put_labels(client, admin, b, [labels["Drama"]])
    # PDF scan: trích xuất lỗi, dù có gán nhãn cũng không tính vào dữ liệu huấn luyện
    scan = client.post(
        "/api/documents",
        files={"file": ("scan.pdf", samples.blank_pdf_bytes(), "application/pdf")},
        headers=admin,
    ).json()["id"]
    put_labels(client, admin, scan, [labels["Drama"]])

    stats = client.get("/api/labels/stats", headers=admin).json()
    assert stats["total_extracted_documents"] == 3
    assert stats["unlabeled_documents"] == 1
    counts = {label["name"]: label["labeled_documents"] for label in stats["labels"]}
    assert counts == {"Comedy": 0, "Drama": 2, "Romance": 1}


def test_stats_requires_staff(client, user):
    assert client.get("/api/labels/stats", headers=user).status_code == 403
