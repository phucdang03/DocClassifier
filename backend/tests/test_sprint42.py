from types import SimpleNamespace as NS

import pytest

from app.services.adaptive import confidence, suggest
from tests.test_answers import dialogue
from tests.test_document_labels import upload


def predict(text, *, history=None, encoder=None, precision=True):
    labels = [
        NS(id=i, name=name, description=None)
        for i, name in enumerate(["Tài chính", "Giáo dục", "Công nghệ"], 1)
    ]
    return suggest(None, NS(owner_id=2), text, labels, encoder, history, use_precision=precision)


@pytest.mark.parametrize(
    "source,score,count,expected",
    [
        ("history", 0.31, 1, "low"),
        ("history", 0.33, 2, "medium"),
        ("semantic", 0.8499, 1, "low"),
        ("semantic", 0.85, 1, "medium"),
        ("phrase", 1, 1, "low"),
        ("phrase", 2, 1, "medium"),
        ("model", 0.54, 1, "medium"),
    ],
)
def test_levels(source, score, count, expected):
    assert confidence([dict(source=source, score=score, count=count)]) == expected


def test_abstain_and_recover():
    assert predict("Mưa rào")["abstention"] == "none"
    assert predict("Tài sản")["abstention"] == "weak"
    assert not predict("Tài sản")["matches"]
    assert predict("Tài sản", precision=False)["matches"][0]["evidence"][0]["partial"]
    text = "Tài sản máy chủ"
    (hit,) = predict(text, history=[(text, [3])])["matches"]
    assert hit["confidence"] == "high" and hit["label_id"] == 3
    assert {e["source"] for e in hit["evidence"]} == {"history", "phrase"}


def test_long_text_preserves_multiple_supported_topics():
    long = (
        "Học bổng cho sinh viên. "
        + "Mô tả chung. " * 25
        + "Chi phí thuê máy chủ, thanh toán hóa đơn."
    )
    assert len(predict(long, precision=False)["matches"]) == 2
    assert [i["label_id"] for i in predict(long)["matches"]] == [2]
    both = predict("Ngân sách đào tạo. " + long)
    assert {m["label_id"] for m in both["matches"]} == {1, 2}
    assert {m["label_id"] for m in predict(long, history=[(long, [1])])["matches"]} == {1, 2}


def test_agreement_and_encoder_abstention(monkeypatch):
    monkeypatch.setattr("app.services.adaptive.semantic", lambda *_: {2: 0.847})
    result = predict("Học bổng và chi phí", encoder=object())
    (item,) = result["matches"]
    assert item["label_id"] == 2 and item["confidence"] == "high"
    assert [e["source"] for e in item["evidence"]] == ["semantic", "phrase"]
    monkeypatch.setattr("app.services.adaptive.semantic", lambda *_: {})
    assert not predict("Học bổng", encoder=object())["matches"]


def test_conversation_cannot_plan_partial_label(client, make_user):
    admin = make_user("owner42@example.org", role="admin")
    owner = make_user("participant42@example.org")
    assert client.post("/api/labels", headers=admin, json=dict(name="Tài chính")).is_success
    doc = upload(client, owner, "Tài sản cần kiểm kê")
    root = f"/api/documents/{doc}"
    url = root + "/discovery/1/adaptive"
    assert client.get(url, headers=admin).status_code == 404
    result = client.get(url, headers=owner).json()
    assert result["matches"] == [] and result["abstention"] == "weak"
    c = NS(owner=owner)
    items = dialogue(client, c, "Tìm kiểm kê").json()["items"]
    response = dialogue(client, c, "Phân loại", items).json()
    assert not response["actions"] and response["items"][0]["abstention"] == "weak"
    assert not client.get(root + "/labels", headers=owner).json()


def test_precision_metrics_count_missed_and_outside_separately():
    from app.scripts.evaluate42 import metrics

    rows = [
        {"truth": ["A"], "m": [{"name": "A", "level": "high"}]},
        {"truth": [], "m": []},
        {"truth": ["B"], "m": []},
        {"truth": [], "m": [{"name": "A", "level": "low"}]},
    ]
    result = metrics(rows, "m")
    assert result["tp"] == result["fp"] == result["fn"] == 1
    assert result["micro_f1"] == 0.5
    assert result["missed_all"] == result["rejected_outside"] == 1
    assert result["levels"]["low"] == {"total": 1, "correct": 0}
    assert metrics(rows[1:3], "m")["precision"] is None
