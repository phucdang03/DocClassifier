import json
from types import SimpleNamespace

import httpx2
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models import AnalysisCall, DocumentContent, SavedAnalysis, TrainingContribution
from app.services import analysis as ai
from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations"]
PREFIX = "Dữ liệu riêng 🏠\n"
EXCERPT = "Hợp đồng thuê nhà. Cọc 5.000.000 VND. Ký ngày 20/02/2026."
TEXT = PREFIX + EXCERPT + "\nKhông gửi phần này."
FIELDS = dict(
    document_type=dict(value="Hợp đồng", quote="Hợp đồng thuê nhà"),
    labels=[dict(value="thuê nhà", quote="Hợp đồng thuê nhà")],
    amount=dict(value="5.000.000", quote="Cọc 5.000.000 VND"),
    currency=dict(value="VND", quote="5.000.000 VND"),
    expiry=None,
)


@pytest.fixture
def flow(client, case, monkeypatch):
    for k, v in dict(
        enabled=True,
        api_key="test-only-credential",
        daily_calls=3,
        daily_micro_usd=50000,
        input_usd_per_million=1,
        output_usd_per_million=2,
    ).items():
        monkeypatch.setattr(settings, "llm_" + k, v)
    doc = upload(client, case.owner, TEXT)
    url = f"/api/documents/{doc}/analysis"
    span = dict(start=len(PREFIX), end=len(PREFIX + EXCERPT))
    sent = []
    factory = httpx2.AsyncClient
    state = SimpleNamespace(
        factory=factory, doc=doc, url=url, sent=sent, raw=json.dumps(FIELDS), failure=None
    )

    def handler(req):
        sent.append(json.loads(req.content))
        if isinstance(state.failure, Exception):
            raise state.failure
        return httpx2.Response(
            state.failure or 200,
            json={"choices": [{"finish_reason": "stop", "message": {"content": state.raw}}]},
        )

    monkeypatch.setattr(
        httpx2,
        "AsyncClient",
        lambda **kwargs: factory(transport=httpx2.MockTransport(handler), **kwargs),
    )

    def preview():
        resp = client.post(url + "/preview", headers=case.owner, json=span)
        assert resp.status_code == 200, resp.text
        info = resp.json()
        assert info["excerpt"] == EXCERPT and info["micro_usd"] > 0 and info["provider"] == "OpenAI"
        return dict(
            **span, token=info["token"], expires=info["expires"], nonce=info["nonce"], consent=True
        )

    state.preview = preview
    state.send = lambda data: client.post(url, headers=case.owner, json=data)
    return state


def change_text(session_factory, doc):
    with session_factory() as db:
        db.get(DocumentContent, doc).text = TEXT + " mới"
        db.commit()


def test_consent(client, case, flow, session_factory, monkeypatch):
    f = flow
    data = f.preview()
    assert f.send(data | dict(consent=False)).status_code == 403
    assert client.post(f.url, headers=case.other, json=data).status_code == 404
    assert f.send(data | dict(start=0)).status_code == 409
    assert f.send(data | dict(expires=1)).status_code == 409
    monkeypatch.setattr(settings, "llm_enabled", False)
    assert f.send(data).status_code == 503
    assert not client.get(f.url, headers=case.owner).json()["enabled"]
    monkeypatch.setattr(settings, "llm_enabled", True)
    change_text(session_factory, f.doc)
    assert f.send(data).status_code == 409
    assert not f.sent


def test_review(client, case, flow, session_factory, caplog):
    f = flow
    data = f.preview()
    response = f.send(data)
    assert response.status_code == 200, response.text
    draft = response.json()
    fields = draft["result"]["fields"]
    assert fields["expiry"] is None
    assert fields["amount"]["value"] == "5.000.000"
    assert fields["labels"][0]["start"] == len(PREFIX)
    assert f.send(data).status_code == 409
    assert len(f.sent) == 1
    assert f.sent[0]["messages"][-1] == dict(role="user", content=EXCERPT)
    assert PREFIX.strip() not in str(f.sent) and "Không gửi" not in str(f.sent)
    assert not f.sent[0]["store"]
    assert settings.llm_api_key not in caplog.text and EXCERPT not in caplog.text
    with session_factory() as db:
        assert not db.get(SavedAnalysis, f.doc)
        assert not db.scalar(select(TrainingContribution))

    def save(keys):
        return client.put(f.url, headers=case.owner, json=dict(**draft, selected=keys))

    assert save(["amount"]).status_code == 422
    assert save(["expiry"]).status_code == 422
    assert save(["amount", "currency"]).status_code == 200
    assert set(client.get(f.url, headers=case.owner).json()["saved"]["fields"]) == {
        "amount",
        "currency",
    }
    assert client.get(f.url, headers=case.other).status_code == 404
    fields["amount"]["value"] = "8"
    assert save(["amount", "currency"]).status_code == 409
    fields["amount"]["value"] = "5.000.000"
    change_text(session_factory, f.doc)
    assert save(["document_type"]).status_code == 409
    assert client.get(f.url, headers=case.owner).json()["saved"] is None


@pytest.mark.parametrize(
    "raw",
    [
        "{",
        "[]",
        json.dumps(FIELDS | {"extra": 1}),
        json.dumps(FIELDS | dict(amount=None)),
        json.dumps(FIELDS | dict(document_type=dict(value="Sai", quote="Sai"))),
        json.dumps(FIELDS | dict(expiry=dict(value="2026-02-20", quote="Ký ngày 20/02/2026"))),
    ],
)
def test_reject_invalid(flow, raw):
    flow.raw = raw
    assert flow.send(flow.preview()).status_code == 502


@pytest.mark.parametrize(
    "failure,code",
    [
        (429, 429),
        (500, 502),
        (httpx2.ConnectError("offline"), 502),
        (httpx2.ReadTimeout("timeout"), 504),
    ],
)
def test_limits_and_fallback(client, case, flow, monkeypatch, failure, code, session_factory):
    monkeypatch.setattr(settings, "llm_daily_calls", 1)
    flow.failure = failure
    assert flow.send(flow.preview()).status_code == code
    assert flow.send(flow.preview()).status_code == 429
    assert len(flow.sent) == 1
    with session_factory() as db:
        assert db.scalar(select(AnalysisCall)).outcome not in ("reserved", "ok")
    root = f"/api/documents/{flow.doc}"
    assert client.get(root + "/discovery/1", headers=case.owner).status_code == 200
    assert client.put(
        root + "/labels?label_set_id=1", headers=case.owner, json={"label_ids": [case.a]}
    ).is_success


def test_budget(flow, monkeypatch):
    monkeypatch.setattr(settings, "llm_daily_micro_usd", 1)
    assert flow.send(flow.preview()).status_code == 429
    assert not flow.sent


def test_value_must_match_and_date_must_be_explicit():
    text = EXCERPT + " Hết hạn 31/12/2027."
    result = ai.verify(
        json.dumps(FIELDS | dict(expiry=dict(value="2027-12-31", quote="Hết hạn 31/12/2027"))),
        text,
        0,
        2,
    )
    assert result["expiry"]["end"] == len(text) - 1
    with pytest.raises(ValueError):
        ai.verify(
            json.dumps(FIELDS | dict(amount=dict(value="000", quote="5.000.000 VND"))), text, 0, 2
        )


def test_deadline_and_no_retry(flow, monkeypatch):
    import asyncio

    calls = []

    async def stall(request):
        calls.append(request.url.host)
        await asyncio.sleep(3)
        raise AssertionError("deadline was ignored")

    factory = flow.factory
    # Replace the mock transport while retaining the actual asyncio deadline.
    monkeypatch.setattr(
        httpx2,
        "AsyncClient",
        lambda **kwargs: factory(transport=httpx2.MockTransport(stall), **kwargs),
    )
    monkeypatch.setattr(settings, "llm_timeout_seconds", 1)
    assert flow.send(flow.preview()).status_code == 504
    assert calls == ["api.openai.com"]
