"""Opt-in CloudWatch EMF. Only numeric measurements and generated IDs leave the API."""

import json
import time
from contextvars import ContextVar
from datetime import UTC, datetime
from functools import lru_cache
from queue import Full, Queue
from threading import Thread
from uuid import uuid4

from sqlalchemy import func, select

from app.core.config import settings
from app.models import Document

trace = ContextVar("trace", default=None)
allowed = {
    "LatencyMs",
    "ServerErrors",
    "QueueAgeSeconds",
    "ProviderErrors",
    "Tokens",
    "ReservedMicroUSD",
}
stream = uuid4().hex


def event(values):
    if (
        not values
        or not values.keys() <= allowed
        or any(type(n) is not int or n < 0 for n in values.values())
    ):
        raise ValueError("Invalid measurement")
    return {
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [
                {
                    "Namespace": "DocClassifier/Lab",
                    "Dimensions": [[]],
                    "Metrics": [{"Name": n} for n in values],
                }
            ],
        },
        "request_id": trace.get() or uuid4().hex,
        **values,
    }


@lru_cache(maxsize=1)
def sink():
    queue = Queue(maxsize=512)

    def send():
        import boto3
        from botocore.config import Config

        logs = None
        while True:
            data = queue.get()
            try:
                if logs is None:
                    session = boto3.Session(region_name=settings.s3_region)
                    if getattr(session.get_credentials(), "method", None) != "iam-role":
                        raise ValueError()
                    client = session.client(
                        "logs",
                        config=Config(
                            ignore_configured_endpoint_urls=True, connect_timeout=3, read_timeout=5
                        ),
                    )
                    try:
                        client.create_log_stream(
                            logGroupName=settings.lab_log_group, logStreamName=stream
                        )
                    except client.exceptions.ResourceAlreadyExistsException:
                        pass
                    logs = client
                logs.put_log_events(
                    logGroupName=settings.lab_log_group,
                    logStreamName=stream,
                    logEvents=[
                        {"timestamp": data["_aws"]["Timestamp"], "message": json.dumps(data)}
                    ],
                )
            except Exception:
                logs = None
                print("CloudWatch delivery failed", flush=True)

    Thread(target=send, daemon=True).start()
    return queue


def emit(**values):
    if settings.lab_log_group:
        try:
            sink().put_nowait(event(values))
        except Full:
            print("CloudWatch queue full", flush=True)


def usage(data):
    total = data.get("total_tokens") if isinstance(data, dict) else None
    if type(total) is int and 0 <= total <= 10000000:
        emit(Tokens=total)


def queue_age(db):
    oldest = db.scalar(
        select(func.min(Document.created_at)).where(
            Document.status.in_(["uploaded", "extracting"]), Document.trashed_at.is_(None)
        )
    )
    now = datetime.now(UTC)
    if oldest and oldest.tzinfo is None:
        oldest = oldest.replace(tzinfo=UTC)
    emit(QueueAgeSeconds=max(0, int((now - oldest).total_seconds())) if oldest else 0)


async def observe(request, call_next):
    if not settings.lab_log_group:
        return await call_next(request)
    marker = trace.set(uuid4().hex)
    start = time.monotonic()
    failed = 1
    try:
        response = await call_next(request)
        failed = int(response.status_code >= 500)
        response.headers["X-Request-ID"] = trace.get()
        return response
    finally:
        emit(LatencyMs=int((time.monotonic() - start) * 1000), ServerErrors=failed)
        trace.reset(marker)
