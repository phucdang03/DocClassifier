import pytest

from app.core.config import settings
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


def upload(client, headers, name="a.txt", data=None, content_type="text/plain"):
    data = samples.txt_bytes() if data is None else data
    return client.post(
        "/api/documents", files={"file": (name, data, content_type)}, headers=headers
    )


def stored_files(storage_dir):
    folder = storage_dir / "uploads"
    return list(folder.iterdir()) if folder.exists() else []


# ---------------------------------------------------------------- luồng chính


def test_requires_login(client):
    assert client.post("/api/documents", files={"file": ("a.txt", b"x")}).status_code == 401
    assert client.get("/api/documents").status_code == 401


def test_upload_txt_is_extracted_in_background(client, user):
    r = upload(client, user)
    assert r.status_code == 201
    assert r.json()["status"] == "uploaded"  # phản hồi trả về ngay
    doc_id = r.json()["id"]

    doc = client.get(f"/api/documents/{doc_id}", headers=user).json()
    assert doc["status"] == "extracted"  # sau khi tác vụ nền chạy xong
    assert doc["file_type"] == "txt"

    content = client.get(f"/api/documents/{doc_id}/content", headers=user).json()
    assert content["text"] == samples.VIETNAMESE
    assert content["metadata"]["word_count"] > 0


def test_upload_docx_and_pdf(client, user):
    r = upload(client, user, "b.docx", samples.docx_bytes(title="Sách DOCX"))
    c = client.get(f"/api/documents/{r.json()['id']}/content", headers=user).json()
    assert c["title"] == "Sách DOCX"
    assert "lãng mạn" in c["text"]

    r = upload(client, user, "c.pdf", samples.pdf_bytes())
    c = client.get(f"/api/documents/{r.json()['id']}/content", headers=user).json()
    assert "Hello PDF world" in c["text"]


def test_text_is_normalized_to_nfc(client, user):
    r = upload(client, user, data=samples.nfd(samples.VIETNAMESE).encode())
    c = client.get(f"/api/documents/{r.json()['id']}/content", headers=user).json()
    assert c["text"] == samples.VIETNAMESE


# ---------------------------------------------------------------- kiểm tra đầu vào


def test_rejects_unsupported_extension(client, user, storage_dir):
    assert upload(client, user, "virus.exe", b"MZ...").status_code == 415
    assert upload(client, user, "noext", b"hello").status_code == 415
    assert stored_files(storage_dir) == []  # không để lại file rác


def test_rejects_content_not_matching_extension(client, user, storage_dir):
    # đuôi .pdf nhưng nội dung là text; Content-Type do client khai cũng bị bỏ qua
    assert upload(client, user, "fake.pdf", b"just text", "application/pdf").status_code == 415
    assert upload(client, user, "fake.docx", b"just text").status_code == 415
    assert upload(client, user, "fake.txt", b"\x00\x01\x02binary\x00").status_code == 415
    assert stored_files(storage_dir) == []


def test_rejects_empty_file(client, user):
    assert upload(client, user, "empty.txt", b"").status_code == 400


def test_rejects_too_large(client, user, storage_dir, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 100)
    assert upload(client, user, data=b"a" * 200).status_code == 413
    assert stored_files(storage_dir) == []


def test_rejects_too_large_by_content_length_header(client, user, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 100)
    r = upload(client, user, data=b"a" * (2 * 1024 * 1024))
    assert r.status_code == 413


def test_filename_cannot_escape_storage(client, user, storage_dir):
    r = upload(client, user, "../../etc/passwd.txt", b"hello")
    assert r.status_code == 201
    assert r.json()["filename"] == "passwd.txt"
    files = stored_files(storage_dir)
    assert len(files) == 1
    assert "passwd" not in files[0].name  # tên trên đĩa là ngẫu nhiên


def test_duplicate_upload_returns_existing_id(client, user, other, storage_dir):
    first = upload(client, user).json()
    r = upload(client, user, "renamed.txt")  # cùng nội dung, khác tên
    assert r.status_code == 409
    assert r.json()["detail"]["document_id"] == first["id"]
    assert len(stored_files(storage_dir)) == 1
    assert upload(client, other).status_code == 201  # người khác upload cùng file thì được


# ---------------------------------------------------------------- lỗi trích xuất


def test_scanned_pdf_is_marked_failed(client, user):
    r = upload(client, user, "scan.pdf", samples.blank_pdf_bytes())
    assert r.status_code == 201  # upload vẫn thành công
    doc = client.get(f"/api/documents/{r.json()['id']}", headers=user).json()
    assert doc["status"] == "failed"
    assert "OCR" in doc["error_message"]
    resp = client.get(f"/api/documents/{doc['id']}/content", headers=user)
    assert resp.status_code == 409


def test_reextract_only_for_failed(client, user):
    failed = upload(client, user, "scan.pdf", samples.blank_pdf_bytes()).json()
    ok = upload(client, user).json()
    assert client.post(f"/api/documents/{failed['id']}/reextract", headers=user).status_code == 200
    assert client.post(f"/api/documents/{ok['id']}/reextract", headers=user).status_code == 409


def test_unexpected_extractor_crash_is_recorded(client, user, monkeypatch):
    from app.services import documents as service

    def boom(*a, **k):
        raise RuntimeError("bug bất ngờ")

    monkeypatch.setattr(service, "extract", boom)
    r = upload(client, user)
    assert r.status_code == 201  # lỗi nền không làm hỏng request
    doc = client.get(f"/api/documents/{r.json()['id']}", headers=user).json()
    assert doc["status"] == "failed"
    assert "bug bất ngờ" not in doc["error_message"]  # không lộ chi tiết nội bộ


# ---------------------------------------------------------------- quyền truy cập


def test_users_only_see_their_own_documents(client, user, other, admin):
    doc_id = upload(client, user).json()["id"]
    assert client.get(f"/api/documents/{doc_id}", headers=other).status_code == 404
    assert client.get(f"/api/documents/{doc_id}/content", headers=other).status_code == 404
    assert client.delete(f"/api/documents/{doc_id}", headers=other).status_code == 404
    assert client.get("/api/documents", headers=other).json() == {"items": [], "total": 0}
    assert client.get(f"/api/documents/{doc_id}", headers=admin).status_code == 404


# ---------------------------------------------------------------- danh sách & xóa


def test_list_pagination_and_status_filter(client, user):
    for i in range(3):
        upload(client, user, f"{i}.txt", f"nội dung số {i}".encode())
    upload(client, user, "scan.pdf", samples.blank_pdf_bytes())

    page = client.get("/api/documents?limit=2&offset=0", headers=user).json()
    assert page["total"] == 4 and len(page["items"]) == 2
    rest = client.get("/api/documents?limit=2&offset=2", headers=user).json()
    assert len(rest["items"]) == 2
    ids = {d["id"] for d in page["items"]} | {d["id"] for d in rest["items"]}
    assert len(ids) == 4  # không trùng giữa các trang

    failed = client.get("/api/documents?status=failed", headers=user).json()
    assert failed["total"] == 1 and failed["items"][0]["filename"] == "scan.pdf"
    assert client.get("/api/documents?limit=0", headers=user).status_code == 422


def test_delete_removes_row_content_and_file(client, user, storage_dir, session_factory):
    from app.models.document import DocumentContent

    doc_id = upload(client, user).json()["id"]
    assert len(stored_files(storage_dir)) == 1
    assert client.delete(f"/api/documents/{doc_id}", headers=user).status_code == 204
    assert client.get(f"/api/documents/{doc_id}", headers=user).status_code == 404
    assert len(stored_files(storage_dir)) == 1
    assert (
        client.delete(f"/api/documents/{doc_id}/purge?confirm=true", headers=user).status_code
        == 200
    )
    assert stored_files(storage_dir) == []
    with session_factory() as db:
        assert db.get(DocumentContent, doc_id) is None  # xóa theo nhờ CASCADE


def test_dashboard_scopes_and_search(client, user, other, admin):
    assert upload(client, user, name="budget_100%.txt").status_code == 201
    assert upload(client, other, name="budgetX100A.txt").status_code == 201
    for actor, n in [(user, 1), (other, 1), (admin, 0)]:
        rows = client.get("/api/documents/activity", headers=actor).json()
        assert len(rows) == 7 and rows[-1]["count"] == n
        assert client.get("/api/documents?search=BUDGET", headers=actor).json()["total"] == n
    result = client.get("/api/documents", params={"search": "_100%"}, headers=user).json()
    assert result["total"] == 1 and result["items"][0]["filename"] == "budget_100%.txt"
