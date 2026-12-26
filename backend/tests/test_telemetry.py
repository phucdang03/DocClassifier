import json
from datetime import UTC, datetime, timedelta
from queue import Queue

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models import Document
from app.services import provider, telemetry
from tests.test_document_labels import upload


def test_alarms(client, make_user, session_factory, monkeypatch):
    events = Queue()
    monkeypatch.setattr(settings, "lab_log_group", "test")
    monkeypatch.setattr(telemetry, "sink", lambda: events)
    monkeypatch.setattr(settings, "llm_daily_calls", 5)
    monkeypatch.setattr(settings, "llm_daily_micro_usd", 500)
    auth = make_user()
    upload(client, auth, "private document canary")
    response = client.get("/health?value=secret-canary", headers=auth)

    async def unavailable():
        raise TimeoutError("secret-canary")

    with session_factory() as db:
        doc = db.scalar(select(Document))
        doc.status = "uploaded"
        doc.created_at = datetime.now(UTC) - timedelta(seconds=200)
        db.flush()
        telemetry.queue_age(db)
        with pytest.raises(provider.HTTPException) as exc:
            provider.invoke(db, "secret-canary", 20, unavailable, lambda _: None)
        assert exc.value.status_code == 504
    telemetry.usage({"total_tokens": 21})
    rows = list(events.queue)
    assert any(row["request_id"] == response.headers["X-Request-ID"] for row in rows)
    assert max(row.get("QueueAgeSeconds", 0) for row in rows) >= 200
    assert any(row.get("ProviderErrors") == 1 and row["ReservedMicroUSD"] == 20 for row in rows)
    assert any(row.get("Tokens") == 21 for row in rows)
    for secret in ("secret-canary", "private document canary", auth["Authorization"].split()[-1]):
        assert secret not in json.dumps(rows)
    with pytest.raises(ValueError):
        telemetry.event({"body": 1})
    from tests.alerts26 import simulate

    simulate(rows)
