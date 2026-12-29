from types import SimpleNamespace

import numpy as np

from app.models import Label, LabelSet
from app.services.adaptive import suggest, topic_signals


def label(i, name, description=None):
    return Label(id=i, name=name, description=description)


def test_boundaries_and_limits():
    labels = [
        label(1, "Tài chính"),
        label(2, "Công nghệ"),
        label(3, "Nhân sự", "Vai trò trong phim"),
    ]

    def hits(text):
        return list(topic_signals(text, labels))

    assert hits("nhân viên và siêumáy chủ, chi phíx") == []
    assert hits("máy" + " " * 600 + "chủ") == []
    assert hits("A. " * 100 + "máy chủ và máy chủ") == []
    result = hits("A. " * 100 + "Máy\nchủ và phần mềm")
    assert result[0][:3] == (2, 2, "Máy\nchủ")
    assert "Máy\nchủ" in result[0][3]


def test_explain_and_preserve_sources(monkeypatch):
    labels = [label(1, "Tài chính"), label(2, "Công nghệ"), label(3, "Pháp lý")]
    group = LabelSet(owner_id=1)
    text = "Ngân sách máy chủ"

    def run(encoder=None, examples=None):
        return suggest(None, group, text, labels, encoder, examples)

    result = run()
    assert [m["label_id"] for m in result["matches"]] == [1, 2]
    assert all(m["evidence"][0]["phrase"] in text for m in result["matches"])
    assert run(None, [(text, [3])])["matches"][0]["label_id"] == 3
    combined = run(lambda batch: np.ones((len(batch), 1)))
    assert [m["confidence"] for m in combined["matches"]] == ["high", "high", "medium"]
    assert (
        "phrase"
        not in suggest(
            None, group, text, labels, lambda batch: np.ones((len(batch), 1)), use_precision=False
        )["sources"]
    )
    failed = run(lambda _: None)
    assert "encoder_error" in failed["unavailable"] and failed["matches"] == result["matches"]
    group.owner_id = None
    monkeypatch.setattr(
        "app.services.adaptive.predictions.classify", lambda *_: SimpleNamespace(scores=[])
    )
    assert run()["matches"] == []


def test_public_data_rejects_drift(tmp_path, monkeypatch):
    import hashlib
    import json

    import pytest

    from app.scripts import evaluate41

    monkeypatch.setattr(evaluate41, "FIXTURES", tmp_path)

    def save(name, rows):
        (tmp_path / name).write_text(json.dumps(rows), encoding="utf8")

    def item(i):
        name = f"{i:03}.txt"
        data = f"sample {i}".encode()
        (tmp_path / name).write_bytes(data)
        return dict(
            file=name,
            title=name,
            revision=str(i),
            label=str(i % 5),
            sha256=hashlib.sha256(data).hexdigest(),
        )

    rows = [item(i) for i in range(40)]
    save("wiki35.json", [item(i) for i in range(40, 45)])
    save("wiki41.json", rows)
    assert len(evaluate41.public_rows(tmp_path)) == 40
    (tmp_path / "000.txt").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed"):
        evaluate41.public_rows(tmp_path)
    rows[1]["revision"] = "40"
    save("wiki41.json", rows)
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate41.public_rows(tmp_path)
