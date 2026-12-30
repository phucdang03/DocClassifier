"""Offline comparison. Public labels were frozen before running these controls."""

import argparse
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from app.scripts.evaluate41 import public_rows
from app.services import adaptive, e5


def score(rows, encoder, *, compare_recall=False, compare_context=False):
    names = sorted({name for _, truth, _ in rows for name in truth})
    labels = [SimpleNamespace(id=i, name=n, description=None) for i, n in enumerate(names)]
    group = SimpleNamespace(owner_id=1)
    modes = [("lexical", None)]
    if encoder is not None:
        modes.append(("semantic", encoder))
    details = []
    for index, (text, truth, _) in enumerate(rows):
        entry = dict(file=f"{index:03}.txt", truth=truth)

        @lru_cache(maxsize=12)
        def cached(batch):
            return encoder(list(batch))

        for name, model in modes:
            for enabled in (False, True):
                result = adaptive.suggest(
                    None,
                    group,
                    text,
                    labels,
                    (lambda batch: cached(tuple(batch))) if model is not None else None,
                    use_precision=enabled or compare_recall or compare_context,
                    use_recall=(enabled and compare_recall) or compare_context,
                    use_context=enabled and compare_context,
                )
                if "encoder_error" in result["unavailable"]:
                    raise RuntimeError("E5 unavailable")
                version = (43 if compare_context else 42 if compare_recall else 41) + int(enabled)
                entry[f"{name}_{version}"] = [
                    dict(
                        name=m["name"],
                        level=m["confidence"] if enabled or compare_context else None,
                    )
                    for m in result["matches"]
                ]
        details.append(entry)
    return details


def metrics(details, key):
    counts = Counter()
    levels = {}
    for item in details:
        truth = set(item["truth"])
        hits = [m["name"] for m in item[key]]
        actual = set(hits)
        if truth:
            counts["in_scope"] += 1
            counts["first"] += int(bool(hits) and hits[0] in truth)
            counts["exact"] += int(actual == truth)
            counts["missed_all"] += int(not hits)
        else:
            counts["outside"] += 1
            counts["rejected_outside"] += int(not hits)
        counts["tp"] += len(actual & truth)
        counts["fp"] += len(actual - truth)
        counts["fn"] += len(truth - actual)
        for match in item[key]:
            if level := match["level"]:
                bucket = levels.setdefault(level, dict(total=0, correct=0))
                bucket["total"] += 1
                bucket["correct"] += int(match["name"] in truth)
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]

    def ratio(a, b):
        return round(a / b, 4) if b else None

    return dict(
        counts,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        micro_f1=ratio(2 * tp, 2 * tp + fp + fn),
        levels=levels,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--sprint", type=int, choices=(41, 42), default=42)
    parser.add_argument("--e5-dir", type=Path)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    rows = public_rows(args.folder, sprint=args.sprint)
    details = score(rows, e5.load(args.e5_dir) if args.e5_dir else None)
    summary = {key: metrics(details, key) for key in details[0] if key not in {"truth", "file"}}
    if args.details:
        summary["details"] = details
    print(json.dumps(summary, ensure_ascii=True))


if __name__ == "__main__":
    main()
