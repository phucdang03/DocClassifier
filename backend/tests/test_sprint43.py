from types import SimpleNamespace as NS

import pytest

from app.scripts.evaluate43 import evaluate, fit, fixture, reliability
from app.services import adaptive

INTRO = "Học bổng cho sinh viên. " + "Ghi chú chung. " * 23
LATE = "Thanh toán hóa đơn đúng hạn."


def labels(text, *, encoder=None, description=None, owner=1, recall=True):
    options = [
        NS(id=1, name="Giáo dục", description=None),
        NS(id=2, name="Tài chính", description=description),
    ]
    return adaptive.suggest(
        None, NS(owner_id=owner, id=1), text, options, encoder, use_recall=recall
    )["matches"]


def test_recover_section_only(monkeypatch):
    text = INTRO + "\r\n" + LATE
    assert len(labels(text, recall=False)) == 1
    assert len(labels(text, description="riêng")) == 1
    for tail in (
        LATE,
        "\nChi phí chi phí",
        "\nChi phí\nHóa đơn",
        "\nChi phí " + "x " * 90 + "hóa đơn",
    ):
        assert len(labels(INTRO + tail)) == 1
    monkeypatch.setattr(adaptive, "semantic", lambda *_: {1: 0.89})
    for encoder in (None, object()):
        first, second = labels(text, encoder=encoder)
        assert first["label_id"] == 1 and second["label_id"] == 2
        assert "Thanh toán" in second["evidence"][0]["excerpt"]
        assert second["confidence"] == "medium"
    monkeypatch.setattr(adaptive.predictions, "classify", lambda *_: NS(scores=[]))
    assert labels(text, owner=None) == []


def test_calibration_smoothing_and_errors():
    rows = [{"truth": ["A"], "x": [{"name": "A", "level": "high"}, {"name": "B", "level": "low"}]}]
    prior, values = fit(rows, "x")
    assert prior == values["medium"] == 0.5
    assert values["low"] == 0.4 and values["high"] == 0.6
    assert reliability(rows, "x", values) == dict(n=2, brier=0.16, ece=0.4)
    assert reliability([], "x", values)["brier"] is None
    with pytest.raises(ValueError, match="No calibration"):
        fit([], "x")


def test_no_overlap_or_label_space_mismatch():
    row = ("Một mẫu", ["A"], "test")
    with pytest.raises(ValueError, match="Repeated"):
        evaluate({"fit": [row], "test": [(" một  MẪU ", ["A"], "test")]}, None)
    with pytest.raises(ValueError, match="Inconsistent"):
        evaluate({"fit": [row], "test": [("khác", ["B"], "test")]}, None)


def test_multi43_regression():
    rows = fixture("multi43.jsonl")
    assert len(rows) == 25
    output = evaluate(
        {
            "fit": [("Học bổng", sorted({n for _, tags, _ in rows for n in tags}), "test")],
            "multi43": rows,
        },
        None,
    )["lexical"]
    old, new = output["pairs"]
    assert new["in_scope"] == 15 and new["recall"] > old["recall"]
    assert output["multi43"]["after"]["fp"] == 0
    assert output["multi43"]["after"]["rejected_outside"] == 5
