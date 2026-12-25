import hmac
import secrets
import time

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field

from app.api.deps import CurrentUser, DbSession
from app.services import analysis as ai
from app.services import answers as service
from app.services.folding import FOLD
from app.services.provider import invoke

router = APIRouter(prefix="/answers", tags=["answers"])


class Approval(ai.Strict):
    expires: int
    nonce: str = Field(pattern="^[0-9a-f]{32}$")
    token: str = Field(pattern="^[0-9a-f]{64}$")
    consent: bool


class Question(ai.Strict):
    question: str = Field(min_length=2, max_length=255)
    document_id: int | None = Field(default=None, gt=0)
    timezone: str = Field(default="Asia/Ho_Chi_Minh", min_length=1, max_length=100)
    approval: Approval | None = None


class Reference(ai.Strict):
    document_id: int = Field(gt=0)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text_revision: str = Field(pattern="^[a-f0-9]{64}$")


@router.post("/source")
def open_source(ref: Reference, db: DbSession, user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if ref.end - ref.start > 420:
        raise HTTPException(422, "Đoạn dẫn quá dài.")
    row = service.resolve(db, user.id, ref.model_dump())
    return dict(
        **service.cite(row, ref.start, ref.end),
        before=row.text[max(0, ref.start - 180) : ref.start],
        after=row.text[ref.end : ref.end + 180],
    )


def answer(refs):
    return dict(
        answer="\n".join(f"[{i}] {ref['quote']}" for i, ref in enumerate(refs, 1))
        or "Chưa đủ bằng chứng trong tài liệu để trả lời câu hỏi này.",
        citations=refs,
        missing_evidence=not refs,
    )


@router.post("")
def ask(data: Question, db: DbSession, user: CurrentUser, response: Response, request: Request):
    response.headers["Cache-Control"] = "no-store"
    q = data.question
    folded = " ".join(q.translate(FOLD).split())
    if any(s in folded for s in ("thang toi", "thang sau", "next month")) and any(
        s in folded for s in ("het han", "dao han", "expire")
    ):
        if not any(key in folded for key in ("hop dong", "contract")) and not data.document_id:
            return answer([])
        return service.expiring(db, user.id, data.document_id, data.timezone)
    refs = service.retrieve(db, user.id, q, data.document_id, request.app.state.encoder)
    approval = data.approval
    if not refs or not ai.enabled():
        if approval:
            raise HTTPException(409, "Nguồn hoặc cấu hình đã thay đổi. Hãy hỏi lại.")
        return answer(refs)
    message = service.context(q, refs)
    quote = dict(
        provider="OpenAI",
        model=ai.MODEL,
        micro_usd=ai.estimate(message, service.PROMPT),
        expires=approval.expires if approval else int(time.time()) + 300,
        nonce=approval.nonce if approval else secrets.token_hex(16),
    )
    token = ai.sign(user.id, "answers-v1", [quote, q, data.document_id, refs])
    if approval is None:
        return dict(**answer(refs), preview=dict(**quote, token=token))
    if not approval.consent:
        raise HTTPException(403, "Chưa đồng ý gửi dữ liệu.")
    if approval.expires <= time.time() or not hmac.compare_digest(approval.token, token):
        raise HTTPException(409, "Nguồn hoặc báo giá đã thay đổi. Hãy hỏi lại.")
    for ref in sorted(refs, key=lambda x: x["document_id"]):
        service.resolve(db, user.id, ref, lock=True)
    selected = invoke(
        db,
        token,
        quote["micro_usd"],
        lambda: ai.request_model(message, service.PROMPT),
        lambda raw: service.verify(raw, q, refs),
    )
    for ref in selected:
        service.resolve(db, user.id, ref)
    return answer(selected)
