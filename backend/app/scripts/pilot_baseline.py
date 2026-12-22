"""Repeatable smoke test only. Never counts towards real pilot acceptance."""

import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from app.services.discovery import rank


def baseline():
    path = Path(__file__).resolve().parents[2] / "tests/fixtures/vi94.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    names = sorted({name for row in rows if row["split"] == "train" for name in row["labels"]})
    labels = [SimpleNamespace(id=i, name=name, description=None) for i, name in enumerate(names)]
    counts = Counter()
    for row in rows:
        if row["split"] in ("validation", "test"):
            guesses = {item["name"] for item in rank(row["text"], labels)}
            outcome = (
                "hit3" if guesses.intersection(row["labels"]) else "miss" if guesses else "empty"
            )
            counts[outcome] += 1
    return dict(scope="synthetic", total=sum(counts.values()), outcomes=counts)


if __name__ == "__main__":
    print(json.dumps(baseline()))
