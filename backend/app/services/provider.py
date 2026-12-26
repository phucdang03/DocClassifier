"""Daily reservations shared by analysis and source-grounded answers."""

import asyncio
from datetime import UTC, datetime

import httpx2
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.models import AnalysisCall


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


def invoke(db, token, cost, request, verify):
    call = reserve(db, token, cost)
    try:
        raw = asyncio.run(request())
        fields = verify(raw)
        call.outcome = "ok"
    except (TimeoutError, httpx2.TimeoutException):
        call.outcome = "timeout"
    except httpx2.HTTPStatusError as exc:
        call.outcome = "rate_limit" if exc.response.status_code == 429 else "provider"
    except (httpx2.HTTPError, OSError):
        call.outcome = "connection"
    except (ValueError, KeyError, IndexError, TypeError, RecursionError):
        call.outcome = "invalid"
    from app.services.telemetry import emit

    emit(ProviderErrors=int(call.outcome != "ok"), ReservedMicroUSD=cost)
    db.commit()
    if call.outcome != "ok":
        code = {"timeout": 504, "rate_limit": 429}.get(call.outcome, 502)
        raise HTTPException(
            code, "Không thể xác minh kết quả AI. Hãy dùng Khám phá hoặc gán thủ công."
        )
    return fields
