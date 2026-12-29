"""Compare frozen label suggestions offline. No uploads, training or database access."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from app.scripts.benchmark_adaptive import ROOT, benchmark
from app.services import e5

FIXTURES = ROOT.parent / "scripts/fixtures"


def public_rows(folder, *, sprint=41):
    if sprint not in (41, 42):
        raise ValueError("Unknown sprint")
    items = json.loads((FIXTURES / f"wiki{sprint}.json").read_text(encoding="utf8"))
    old = json.loads((FIXTURES / "wiki35.json").read_text(encoding="utf8"))
    expected = {key: 8 if sprint == 41 else 5 for key in {i["label"] for i in old}}
    if sprint == 42:
        old += json.loads((FIXTURES / "wiki41.json").read_text(encoding="utf8"))
        expected["outside"] = 10
    if Counter(i["label"] for i in items) != expected:
        raise ValueError("Unexpected evaluation cohort")
    for key in ("revision", "title", "sha256"):
        unique = {i[key] for i in items}
        if len(unique) != sum(expected.values()) or unique.intersection(i[key] for i in old):
            raise ValueError("Duplicate or previously used public sample")
    rows = []
    for i, item in enumerate(items):
        name = f"{i:03}.txt"
        path = folder / name
        if (
            item["file"] != name
            or not path.is_file()
            or path.is_symlink()
            or path.stat().st_size > 7200
        ):
            raise ValueError(f"Invalid sample {name}")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError(f"Changed sample {name}")
        rows.append((raw.decode(), [] if item["label"] == "outside" else [item["label"]], "test"))
    return rows


def compare(rows, encoder, *, history):
    old = benchmark(rows, None, use_phrases=False, use_precision=False)
    current = benchmark(rows, encoder, use_precision=False)
    modes = {"before": old["lexical"], "after": current["lexical"]}
    if history:
        modes.update(
            before_history=old["lexical+history"], after_history=current["lexical+history"]
        )
    if encoder:
        modes["e5"] = current["e5"]
        if history:
            modes["e5_history"] = current["e5+history"]
    for counts in modes.values():
        tp = counts["tp"]
        counts["micro_f1"] = round(2 * tp / (2 * tp + counts["fp"] + counts["fn"]), 4)
    return modes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-dir", type=Path, required=True)
    parser.add_argument("--e5-dir", type=Path)
    args = parser.parse_args()
    wiki = public_rows(args.wiki_dir)
    encoder = e5.load(args.e5_dir) if args.e5_dir else None
    raw = (ROOT / "tests/fixtures/vi94.jsonl").read_text(encoding="utf8")
    rows = [(r["text"], r["labels"], r["split"]) for r in map(json.loads, raw.splitlines())]
    print(
        json.dumps(
            dict(
                vi94=compare(rows, encoder, history=True),
                wiki41=compare(wiki, encoder, history=False),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
