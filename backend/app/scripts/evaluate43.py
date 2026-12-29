"""Offline evidence calibration and recall regression. Never writes model state."""

import argparse
import json
from pathlib import Path

from app.scripts.evaluate41 import ROOT, public_rows
from app.scripts.evaluate42 import metrics, score
from app.services import e5

LEVELS = ("low", "medium", "high")


def fit(rows, key):
    counts = metrics(rows, key)["levels"]
    total = sum(x["total"] for x in counts.values())
    if not total:
        raise ValueError("No calibration predictions")
    prior = (sum(x["correct"] for x in counts.values()) + 1) / (total + 2)
    estimates = {}
    for level in LEVELS:
        bucket = counts.get(level, {"correct": 0, "total": 0})
        estimates[level] = (bucket["correct"] + 4 * prior) / (bucket["total"] + 4)
    return prior, estimates


def reliability(rows, key, estimates):
    levels = metrics(rows, key)["levels"]
    n = sum(x["total"] for x in levels.values())
    if not n:
        return dict(n=0, brier=None, ece=None)
    brier = error = 0
    for level, bucket in levels.items():
        t, c, p = bucket["total"], bucket["correct"], estimates[level]
        brier += c * (1 - p) ** 2 + (t - c) * p**2
        error += abs(c - t * p)
    return dict(n=n, brier=round(brier / n, 5), ece=round(error / n, 5))


def fixture(name, split=None):
    path = ROOT / "tests/fixtures" / name
    return [
        (r["text"], r["labels"], "test")
        for r in map(json.loads, path.read_text(encoding="utf8").splitlines())
        if not split or r["split"] == split
    ]


def evaluate(groups, encoder):
    seen = set()
    for rows in groups.values():
        for text, _, _ in rows:
            canonical = " ".join(text.casefold().split())
            if canonical in seen:
                raise ValueError("Repeated document")
            seen.add(canonical)
    names = set(x for _, tags, _ in groups["fit"] for x in tags)
    if any({x for _, tags, _ in rows for x in tags} != names for rows in groups.values()):
        raise ValueError("Inconsistent label space")
    results = {name: score(rows, encoder, compare_recall=True) for name, rows in groups.items()}
    summary = {}
    for mode in ["lexical", "semantic"] if encoder else ["lexical"]:
        key = mode + "_43"
        prior, buckets = fit(results["fit"], key)
        base = {level: prior for level in LEVELS}
        report = dict(
            prior=prior, estimates=buckets, fit_counts=metrics(results["fit"], key)["levels"]
        )
        for name, rows in results.items():
            if name == "fit":
                continue
            report[name] = dict(
                before=metrics(rows, mode + "_42"),
                after=metrics(rows, key),
                constant=reliability(rows, key, base),
                calibrated=reliability(rows, key, buckets),
            )
            if name == "multi43":
                subset = [r for r in rows if len(r["truth"]) > 1]
                report["pairs"] = [metrics(subset, k) for k in (mode + "_42", key)]
        summary[mode] = report
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki41", type=Path, required=True)
    parser.add_argument("--wiki42", type=Path, required=True)
    parser.add_argument("--e5-dir", type=Path)
    args = parser.parse_args()
    encoder = e5.load(args.e5_dir) if args.e5_dir else None
    public = evaluate(
        {
            "fit": public_rows(args.wiki41),
            "multi43": fixture("multi43.jsonl"),
            "wiki42": public_rows(args.wiki42, sprint=42),
        },
        encoder,
    )
    synthetic = evaluate(
        {
            "fit": fixture("vi94.jsonl", "validation"),
            "vi94": fixture("vi94.jsonl", "test"),
        },
        encoder,
    )
    print(json.dumps({"five": public, "four": synthetic}))


if __name__ == "__main__":
    main()
