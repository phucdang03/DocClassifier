"""Recovery, cancellation and publication fences for Sprint 17."""

from datetime import datetime, timedelta, timezone
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from sqlalchemy import func, select

from app.core.config import settings
from app.models import Document, DocumentContent, ModelVersion, TrainingJob
from app.services import documents, extraction, jobs
from tests import samples
from tests.test_documents import upload

pytest_plugins = ["tests.test_annotations", "tests.test_training"]


def stale(db, doc_id):
    doc = db.get(Document, doc_id)
    doc.extraction_started_at = datetime.now(timezone.utc) - timedelta(days=2)
    db.commit()


def test_interrupt_cancel_retry(client, case, session_factory, monkeypatch):
    monkeypatch.setattr(settings, "inline_extraction", False)

    def submit():
        return upload(client, case.owner, "batch.txt", b"Task seventeen")

    doc = submit().json()["id"]
    path = f"/api/documents/{doc}"
    assert submit().status_code == 409
    assert client.post(path + "/cancel", headers=case.other).status_code == 404
    with session_factory() as db:
        abandoned = documents.claim_extraction(db, doc, automatic=True)
        stale(db, doc)
    assert documents.run_extraction(session_factory)
    documents.process_document(doc, session_factory, abandoned)
    assert not documents.run_extraction(session_factory)
    assert client.get(path, headers=case.owner).json()["extraction_attempts"] == 2
    with session_factory() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(DocumentContent)
                .where(DocumentContent.document_id == doc)
            )
            == 1
        )
    cancelled = upload(client, case.owner, "stop.txt", b"stop here").json()["id"]
    path = f"/api/documents/{cancelled}"
    with session_factory() as db:
        token = documents.claim_extraction(db, cancelled, automatic=True)
    assert client.post(path + "/cancel", headers=case.owner).json()["error_message"] == "Đã hủy"
    documents.process_document(cancelled, session_factory, token)
    assert client.get(path + "/content", headers=case.owner).status_code == 409
    for _ in range(2):
        client.post(path + "/reextract", headers=case.owner)
    assert documents.run_extraction(session_factory)
    assert client.get(path + "/content", headers=case.owner).json()["text"] == "stop here"


def test_exhausted(client, case, session_factory, monkeypatch):
    monkeypatch.setattr(settings, "inline_extraction", False)
    doc = upload(client, case.owner, "retry.txt", b"crash").json()["id"]
    for _ in range(3):
        with session_factory() as db:
            assert documents.claim_extraction(db, doc, automatic=True)
            stale(db, doc)
    assert documents.run_extraction(session_factory)
    assert not documents.run_extraction(session_factory)
    with session_factory() as db:
        assert db.get(Document, doc).status == "failed"
        assert db.get(Document, doc).extraction_attempts == 3


def test_single_model(client, case, draft, session_factory):
    assert client.post(draft + "/freeze", headers=case.admin).status_code == 200

    def submit(actor):
        return client.post(draft + "/train/jobs", headers=actor, json={})

    assert submit(case.owner).status_code == 403
    number = submit(case.admin).json()["id"]
    with session_factory() as db:
        task = db.get(TrainingJob, number)
        task.state, task.attempts = "failed", 3
        db.commit()
    resumed = submit(case.admin).json()
    assert resumed["state"] == "queued" and resumed["attempts"] == 0
    assert submit(case.admin).json()["id"] == number
    with session_factory() as db:
        first = jobs.reserve(db)
        db.get(TrainingJob, number).started = 0
        db.commit()
        second = jobs.reserve(db)
    jobs.execute(session_factory, *first)
    jobs.execute(session_factory, *second)
    jobs.execute(session_factory, *second)
    result = client.get(f"/api/training-jobs/{number}", headers=case.admin).json()
    assert result["state"] == "done" and result["attempts"] == 2
    assert submit(case.admin).json()["model_id"] == result["model_id"]
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(ModelVersion)) == 1


def test_correct_ocr(client, case, monkeypatch):
    calls = []

    def recognize(path, page):
        calls.append(page)
        return "Hợp đồng thuế nhà"

    monkeypatch.setattr(extraction, "ocr_page", recognize)
    pdf = PdfWriter(clone_from=PdfReader(BytesIO(samples.pdf_bytes())))
    pdf.add_blank_page(width=300, height=300)
    data = BytesIO()
    pdf.write(data)
    doc = upload(client, case.owner, "mixed.pdf", data.getvalue(), "application/pdf").json()["id"]
    url = f"/api/documents/{doc}/content"
    content = client.get(url, headers=case.owner).json()
    assert calls == [2] and content["metadata"]["ocr_pages"] == [2]
    body = {
        "expected_revision": content["metadata"]["text_revision"],
        "text": content["text"].replace("thuế", "thuê"),
    }
    assert client.patch(url, headers=case.staff, json=body).status_code == 404
    assert client.patch(url, headers=case.owner, json=body).json()["metadata"]["corrected"]
    assert client.patch(url, headers=case.owner, json=body).status_code == 409
    assert (
        client.get(f"/api/documents/{doc}/original", headers=case.owner).content == data.getvalue()
    )
    assert client.get("/api/documents?search=thue+nha", headers=case.owner).json()["total"] == 1
