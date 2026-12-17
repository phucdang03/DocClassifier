import json
from pathlib import Path

import pytest

from app.scripts.benchmark_vi import run


def examples():
    path = Path(__file__).parent / "fixtures" / "vi94.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


def test_vi_validation_is_independent_of_test_labels():
    rows = examples()
    first = run(rows)
    assert first["sizes"] == {"train": 40, "validation": 20, "test": 20}
    assert len(first["grid"]) == 56
    for row in rows:
        if row["split"] == "test":
            row["labels"] = ["Tài chính"]
    second = run(rows)
    assert first["grid"] == second["grid"]
    assert first["candidate"]["config"] == second["candidate"]["config"]
    assert first["candidate"]["predictions"] == second["candidate"]["predictions"]
    assert first["candidate"]["metrics"] != second["candidate"]["metrics"]


def test_vi_blocks_duplicated_prefix():
    rows = examples()
    rows[-1]["text"] = "   " + rows[0]["text"].upper()
    with pytest.raises(ValueError, match="Duplicate prefix"):
        run(rows)
