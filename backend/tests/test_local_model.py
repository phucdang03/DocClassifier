import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

from app.docclassifier_core.inference import classify_text
from app.scripts import local_model, local_preview

FIXTURE = Path(__file__).parent / "fixtures" / "vi94.jsonl"


def test_round_trip():
    original = local_model.train(FIXTURE)
    restored = local_model.decode(local_model.encode(original))
    for line in FIXTURE.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        assert classify_text(original, row["text"]) == classify_text(restored, row["text"])


def test_train_and_review(tmp_path, monkeypatch, capsys):
    samples = tmp_path / "set.jsonl"
    samples.write_text(
        "\n".join(
            json.dumps(dict(text=t, labels=labels, split=split))
            for t, labels, split in [
                ("học bổng", ["Giáo dục", "Chung"], "train"),
                ("hợp đồng", ["Pháp lý", "Chung"], "train"),
                ("học bổng", ["Ẩn"], "test"),
            ]
        ),
        encoding="utf-8",
    )
    path = tmp_path / "model.json"
    local_model.main([str(samples), str(path)])
    digest = capsys.readouterr().out.strip()
    assert digest == hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(SystemExit):
        local_model.main([str(samples), str(path)])
    docs = tmp_path / "docs"
    docs.mkdir()
    for name in ("1", "2", "3"):
        (docs / (name + ".txt")).write_text("học bổng", encoding="utf8")
    (docs / "4.txt").write_text("xyzzy")
    out = tmp_path / "out.json"
    args = [str(docs), "--model", str(path), "--sha256", digest, "--review", "--output", str(out)]
    monkeypatch.setattr(sys, "stdin", io.StringIO("a\n"))
    with pytest.raises(SystemExit):
        local_preview.main(args)
    assert not out.exists()
    monkeypatch.setattr(sys, "stdin", io.StringIO("0\n1,1\n2\nn\n\n"))
    assert local_preview.main(args) == 0
    report = json.loads(out.read_bytes())
    assert report["model_sha256"] == digest
    assert "Ẩn" not in report["model_labels"]
    a, b, c, d = report["items"]
    assert a["approved_labels"] == ["Giáo dục"]
    assert a["decision"] == "accepted" and a["actions"] == ["assign_labels"]
    assert b["decision"] == "rejected" and c["decision"] == "skipped"
    assert not b["actions"] and not c["approved_labels"]
    assert d["status"] == "no_match" and not d["actions"]


@pytest.mark.parametrize(
    "change",
    [
        {"idf": [float("nan")]},
        {"models": [["X", [1]]]},
        {"threshold": 1.5},
        {"sklearn": "old"},
        {"terms": ["x", "x"]},
        {"models": [["A", None], ["a", None]]},
    ],
)
def test_invalid_schema(change):
    obj = json.loads(local_model.encode(local_model.train(FIXTURE)))
    with pytest.raises(ValueError):
        local_model.decode(json.dumps({**obj, **change}))


def test_digest_before_parse(tmp_path):
    path = tmp_path / "model.json"
    path.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="SHA-256"):
        local_model.load_model(path, "0" * 64)
    with pytest.raises(ValueError, match="JSON"):
        local_model.load_model(path, hashlib.sha256(path.read_bytes()).hexdigest())


@pytest.mark.parametrize(
    "args",
    [
        ["--model", "fake.json"],
        ["--label", "abc", "--sha256", "bad"],
        ["--model", "fake", "--label", "abc"],
    ],
)
def test_mode_errors(args, tmp_path):
    with pytest.raises(SystemExit) as exc:
        local_preview.main([str(tmp_path), *args])
    assert exc.value.code == 2
