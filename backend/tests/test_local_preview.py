import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app.scripts import local_preview as cli
from tests import samples


def test_cli_no_server(tmp_path):
    inputs = {
        "a.PDF": samples.pdf_bytes(["Contract renewal"]),
        "b.docx": samples.docx_bytes(["Học bổng tuyển sinh"]),
        "c.txt": "Học bổng PRIVATE_STRING".encode(),
        "d.txt": b"xyz",
    }
    for name, data in inputs.items():
        (tmp_path / name).write_bytes(data)
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "ignored.txt").write_text("Contract")
    (tmp_path / ".private.txt").write_text("Contract")
    (tmp_path / "ignored.csv").touch()
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.scripts.local_preview",
            str(tmp_path),
            "--label",
            "Contract",
            "--label",
            "Học bổng",
            "--label",
            "Tuyển sinh",
        ],
        env={k: v for k, v in os.environ.items() if k not in {"DATABASE_URL", "SECRET_KEY"}},
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        check=True,
    )
    assert b"PRIVATE_STRING" not in result.stdout + result.stderr
    assert str(tmp_path).encode() not in result.stdout
    items = json.loads(result.stdout)["items"]
    assert [row["file"] for row in items] == list(inputs)
    assert items[0]["suggestions"][0]["name"] == "Contract"
    assert {s["name"] for s in items[1]["suggestions"]} == {"Học bổng", "Tuyển sinh"}
    assert items[2]["actions"] == ["assign_labels"]
    assert items[3]["status"] == "no_match"
    assert {name: (tmp_path / name).read_bytes() for name in inputs} == inputs


def test_partial_report(tmp_path):
    for name, data in [
        ("a.docx", b"broken"),
        ("b.pdf", samples.encrypted_pdf_bytes()),
        ("c.pdf", samples.blank_pdf_bytes()),
        ("d.txt", b"contract" * 4000),
    ]:
        (tmp_path / name).write_bytes(data)
    output = tmp_path / "result.json"
    args = [str(tmp_path), "--label", "contract", "--output", str(output)]
    assert cli.main(args) == 1
    before = output.read_bytes()
    items = json.loads(before)["items"]
    assert [i["status"] for i in items[:3]] == ["no_text_or_invalid"] * 3
    assert items[3]["truncated"]
    with pytest.raises(SystemExit) as ex:
        cli.main(args)
    assert ex.value.code == 2
    assert output.read_bytes() == before


@pytest.mark.skipif(os.name == "nt", reason="Windows link creation may require privileges")
def test_scope(tmp_path):
    root = tmp_path / "in"
    root.mkdir()
    outside = tmp_path / "other.txt"
    outside.write_text("secret")
    (root / "link.txt").symlink_to(outside)
    (root / "hard.txt").hardlink_to(outside)
    os.mkfifo(root / "pipe.txt")
    assert [i["status"] for i in cli.scan(root, ["secret"])["items"]] == ["skipped"] * 3
    alias = tmp_path / "alias"
    alias.symlink_to(root)
    with pytest.raises(ValueError):
        cli.scan(alias, ["secret"])


def test_limits(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_bytes(b"123")
    monkeypatch.setattr(cli, "MAX_BYTES", 2)
    assert cli.scan(tmp_path, ["test"])["items"][0]["status"] == "too_large"
    monkeypatch.setattr(cli, "MAX_FILES", 0)
    with pytest.raises(ValueError):
        cli.scan(tmp_path, ["test"])
    monkeypatch.setattr(cli, "MAX_ENTRIES", 0)
    with pytest.raises(ValueError):
        cli.scan(tmp_path, ["test"])


@pytest.mark.parametrize(
    "args",
    [
        ["--label", " "],
        ["--label", "abc", "--label", "ABC"],
        ["--label", "abc", "--output", "bad.txt"],
    ],
)
def test_invalid_options(tmp_path, args):
    with pytest.raises(SystemExit) as ex:
        cli.main([str(tmp_path), *args])
    assert ex.value.code == 2
