import asyncio
import hmac
import secrets
import time
from datetime import UTC, datetime
from hashlib import sha256

import httpx2
from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.models import AnalysisCall, DocumentContent, SavedAnalysis
from app.services import analysis as ai
from app.services.documents import get_accessible_document

router = APIRouter(prefix="/{document_id}/analysis", tags=["analysis"])


class Selection(ai.Strict):
    start: int = Field(ge=0)
    end: int = Field(gt=0)


class Consent(Selection):
    consent: bool
    expires: int
    nonce: str = Field(pattern="^[a-f0-9]{32}$")
    token: str = Field(pattern="^[a-f0-9]{64}$")


class Review(ai.Strict):
    result: dict
    signature: str = Field(pattern="^[a-f0-9]{64}$")
    selected: list[str] = Field(min_length=1, max_length=5)


def source(db, user, document_id, *, lock=False):
    doc = get_accessible_document(db, user, document_id, for_update=lock)
    text = db.scalar(select(DocumentContent.text).where(DocumentContent.document_id == document_id))
    if doc.status != "extracted" or not text:
        raise HTTPException(409, "Tài liệu chưa có văn bản.")
    return text, sha256(text.encode()).hexdigest()


@router.get("")
def status(document_id: int, db: DbSession, user: CurrentUser, response: Response):
    _, revision = source(db, user, document_id)
    row = db.get(SavedAnalysis, document_id)
    response.headers["Cache-Control"] = "no-store"
    return dict(
        enabled=ai.enabled(),
        max_chars=ai.MAX_CHARS,
        saved=row.result if row and row.result["text_revision"] == revision else None,
    )


def quote(db, user, document_id, selection, expires, nonce, *, lock=False):
    text, revision = source(db, user, document_id, lock=lock)
    if not ai.enabled():
        raise HTTPException(503, "Phân tích bên ngoài đang tắt. Bạn vẫn có thể dùng Khám phá.")
    start, end = selection.start, selection.end
    excerpt = text[start:end]
    if not excerpt.strip() or end > len(text) or len(excerpt) > ai.MAX_CHARS:
        raise HTTPException(422, "Chọn đoạn văn bản hợp lệ trong giới hạn.")
    return dict(
        document_id=document_id,
        text_revision=revision,
        start=start,
        end=end,
        excerpt=excerpt,
        provider="OpenAI",
        model_version=ai.MODEL,
        prompt_version=ai.PROMPT_VERSION,
        micro_usd=ai.estimate(excerpt),
        expires=expires,
        nonce=nonce,
    )


@router.post("/preview")
def preview(
    document_id: int, data: Selection, db: DbSession, user: CurrentUser, response: Response
):
    details = quote(db, user, document_id, data, int(time.time()) + 300, secrets.token_hex(16))
    response.headers["Cache-Control"] = "no-store"
    return dict(**details, token=ai.sign(user.id, "send", details))


def reserve(db, token, cost):
    # Serialize the global daily ceiling across API workers. Never hold locks over HTTP.
    if db.get_bind().dialect.name == "postgresql":
        db.execute(select(func.pg_advisory_xact_lock(2018001)))
    today = datetime.now(UTC).date()
    if db.get(AnalysisCall, token):
        raise HTTPException(409, "Yêu cầu đã được sử dụng. Hãy xem trước lại.")
    count, used = db.execute(
        select(func.count(), func.sum(AnalysisCall.micro_usd)).where(AnalysisCall.day == today)
    ).one()
    if count >= settings.llm_daily_calls or (used or 0) + cost > settings.llm_daily_micro_usd:
        raise HTTPException(429, "Đã đạt giới hạn lượt hoặc ngân sách. Hãy dùng Khám phá.")
    call = AnalysisCall(token=token, day=today, micro_usd=cost, outcome="reserved")
    db.add(call)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Yêu cầu đã được sử dụng.")
    return call


@router.post("")
def analyze(document_id: int, data: Consent, db: DbSession, user: CurrentUser, response: Response):
    if not data.consent:
        raise HTTPException(403, "Chưa đồng ý gửi đoạn văn bản.")
    details = quote(db, user, document_id, data, data.expires, data.nonce, lock=True)
    if data.expires <= time.time() or not hmac.compare_digest(
        data.token, ai.sign(user.id, "send", details)
    ):
        raise HTTPException(409, "Nội dung hoặc báo giá đã đổi. Hãy xem trước lại.")
    call = reserve(db, data.token, details["micro_usd"])
    excerpt = details.pop("excerpt")
    try:
        raw = asyncio.run(ai.request_model(excerpt))
        fields = ai.verify(raw, excerpt, data.start, document_id)
        call.outcome = "ok"
    except (TimeoutError, httpx2.TimeoutException):
        call.outcome = "timeout"
    except httpx2.HTTPStatusError as exc:
        call.outcome = "rate_limit" if exc.response.status_code == 429 else "provider"
    except (httpx2.HTTPError, OSError):
        call.outcome = "connection"
    except (ValueError, KeyError, IndexError, TypeError, RecursionError):
        call.outcome = "invalid"
    db.commit()
    if call.outcome != "ok":
        code = {"timeout": 504, "rate_limit": 429}.get(call.outcome, 502)
        raise HTTPException(
            code, "Không thể xác minh kết quả AI. Hãy dùng Khám phá hoặc gán thủ công."
        )
    _, revision = source(db, user, document_id)
    if revision != details["text_revision"]:
        raise HTTPException(409, "Tài liệu đã thay đổi. Hãy xem trước lại.")
    result = {
        k: details[k]
        for k in ("document_id", "text_revision", "provider", "model_version", "prompt_version")
    }
    result["fields"] = fields
    response.headers["Cache-Control"] = "no-store"
    return dict(result=result, signature=ai.sign(user.id, "review", result))


@router.put("")
def save(document_id: int, data: Review, db: DbSession, user: CurrentUser):
    _, revision = source(db, user, document_id, lock=True)
    result = data.result
    if (
        not hmac.compare_digest(data.signature, ai.sign(user.id, "review", result))
        or result.get("document_id") != document_id
        or result.get("text_revision") != revision
    ):
        raise HTTPException(409, "Kết quả đã thay đổi. Hãy phân tích lại.")
    keys = set(data.selected)
    if not keys <= {k for k, v in result["fields"].items() if v} or (
        ("amount" in keys) != ("currency" in keys)
    ):
        raise HTTPException(422, "Chọn trường có bằng chứng và giữ số tiền cùng tiền tệ.")
    result["fields"] = {k: v for k, v in result["fields"].items() if k in keys}
    db.merge(SavedAnalysis(document_id=document_id, result=result))
    db.commit()
    return result
