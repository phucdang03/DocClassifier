from types import SimpleNamespace as NS

import pytest

from app.scripts.evaluate42 import metrics, score
from app.scripts.evaluate43 import fixture
from app.scripts.evaluate44 import check, cross_validate, estimates
from app.services import adaptive


def predict(text, **kwargs):
    labels = [
        NS(id=i, name=n, description=None)
        for i, n in enumerate(["Nhân sự", "Tài chính", "Giáo dục", "Công nghệ"])
    ]
    return adaptive.suggest(
        None, NS(owner_id=1), text, labels, kwargs.pop("encoder", None), **kwargs
    )["matches"]


def test_exclusion_scope_and_offsets(monkeypatch):
    text = "Không đề cập đến tài chính và ngân hàng nhưng có học bổng cho sinh viên."
    monkeypatch.setattr(adaptive, "semantic", lambda *_: {1: 0.95, 2: 0.89})
    hits = predict(text, encoder=object())
    assert [h["name"] for h in hits] == ["Giáo dục"]
    assert hits[0]["evidence"][-1]["excerpt"] in text
    assert not predict("Không liên quan đến tài chính hay tiền thưởng.")
    for text in [
        "Không chỉ có hóa đơn.",
        "Hóa đơn chưa được thanh toán.",
        "Không bàn về ngân hàng. Kế toán rà soát số dư.",
    ]:
        assert predict(text)[0]["name"] == "Tài chính"
    assert predict("Không được sao lưu dữ liệu ra ngoài.")[0]["name"] == "Công nghệ"


def test_flat_sentence_and_weak_mentions():
    start = "Giáo viên giảng dạy cho sinh viên. " + "Các bên cùng xác nhận. " * 15
    end = "Bộ phận kế toán kiểm tra toàn bộ hóa đơn và thực hiện thanh toán cho đối tác."
    assert len(predict(start + end, use_context=False)) == 1
    items = predict(start + end)
    assert {i["name"] for i in items} == {"Giáo dục", "Tài chính"}
    assert items[1]["evidence"][0]["excerpt"] in start + end
    assert len(predict(start + end.rstrip("."))) == 1
    assert len(predict(start + end.replace("hóa đơn", "kế toán"))) == 1
    assert len(predict(start + "Không đề cập đến " + end)) == 1
    assert len(predict("Ngân hàng tổ chức tuyển dụng nhân viên và phỏng vấn.")) == 2
    assert len(predict("Tuyển dụng nhân viên và phỏng vấn tại ngân hàng.")) == 1


def test_evaluation_fixtures():
    rows = fixture("challenge44.jsonl")
    assert len(rows) == 20
    check({"a": rows, "b": fixture("multi43.jsonl")})
    with pytest.raises(ValueError, match="Repeated"):
        check({"a": rows, "b": rows})
    details = score(rows, None, compare_context=True)
    old, new = [metrics(details, k) for k in ["lexical_43", "lexical_44"]]
    assert new["fp"] < old["fp"] and new["fn"] < old["fn"]
    assert new["rejected_outside"] == 5
    assert (
        metrics(score(fixture("vi94.jsonl", "test"), None, compare_context=True), "lexical_44")[
            "tp"
        ]
        >= 27
    )


def test_ordered_calibration():
    rows = [
        dict(truth=["A"], hits=[dict(name=n, level=level)])
        for n, level in [("A", "low"), ("B", "medium"), ("A", "high")] * 5
    ]
    model = estimates(rows, "hits")["ordered"]
    assert 0 <= model["low"] <= model["medium"] <= model["high"] <= 1
    values = cross_validate(rows, "hits")
    assert values == cross_validate(rows, "hits") and all(0 <= v <= 1 for v in values.values())
