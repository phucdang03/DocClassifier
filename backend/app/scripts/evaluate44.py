"""Compare S43 and S44 and cross-validate ordinal calibration by document."""

import argparse
import json
from pathlib import Path

from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import KFold

from app.scripts.evaluate41 import public_rows
from app.scripts.evaluate42 import metrics, score
from app.scripts.evaluate43 import LEVELS, fit, fixture, reliability
from app.services import e5


def check(groups):
    seen = set()
    names = None
    for rows in groups.values():
        tags = {n for _, labels, _ in rows for n in labels}
        if names is not None and tags != names:
            raise ValueError("Inconsistent label space")
        names = tags
        for text, _, _ in rows:
            value = " ".join(text.casefold().split())
            if value in seen:
                raise ValueError("Repeated document")
            seen.add(value)


def estimates(rows, key):
    prior, values = fit(rows, key)
    levels = metrics(rows, key)["levels"]
    weights = [4 + levels.get(level, {}).get("total", 0) for level in LEVELS]
    fitted = IsotonicRegression().fit_transform(
        range(3), [values[level] for level in LEVELS], sample_weight=weights
    )
    return dict(
        constant=dict.fromkeys(LEVELS, prior),
        smoothed=values,
        ordered=dict(zip(LEVELS, fitted, strict=True)),
    )


def cross_validate(rows, key):
    # A document's predictions must all be in the same fold.
    folds = KFold(n_splits=5, shuffle=True, random_state=44)
    sums = {}
    total = 0
    for train, test in folds.split(rows):
        models = estimates([rows[i] for i in train], key)
        held = [rows[i] for i in test]
        for name, model in models.items():
            values = reliability(held, key, model)
            sums[name] = sums.get(name, 0) + (values["brier"] or 0) * values["n"]
        total += values["n"]
    return {k: round(v / total, 5) for k, v in sums.items()}


def evaluate(groups, encoder):
    check(groups)
    details = {k: score(rows, encoder, compare_context=True) for k, rows in groups.items()}
    report = {}
    for mode in ["lexical", "semantic"] if encoder else ["lexical"]:
        old, new = mode + "_43", mode + "_44"
        public = details["wiki41"] + details["wiki42"]
        models = estimates(public, new)
        result = {"cv_brier": cross_validate(public, new)}
        for name, rows in details.items():
            result[name] = [metrics(rows, k) for k in (old, new)]
            if name in {"challenge44", "blind44"}:
                result[name + "_calibration"] = {
                    kind: reliability(rows, new, model) for kind, model in models.items()
                }
            if name == "multi43":
                pairs = [row for row in rows if len(row["truth"]) > 1]
                result["pairs"] = [metrics(pairs, k) for k in (old, new)]
        report[mode] = result
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wiki41", type=Path, required=True)
    p.add_argument("--wiki42", type=Path, required=True)
    p.add_argument("--e5-dir", type=Path)
    args = p.parse_args()
    encoder = e5.load(args.e5_dir) if args.e5_dir else None
    groups = {
        "wiki41": public_rows(args.wiki41),
        "wiki42": public_rows(args.wiki42, sprint=42),
        "multi43": fixture("multi43.jsonl"),
        "challenge44": fixture("challenge44.jsonl"),
        "blind44": fixture("blind44.jsonl"),
    }
    report = evaluate(groups, encoder)
    vi = score(fixture("vi94.jsonl", "test"), encoder, compare_context=True)
    for mode, result in report.items():
        result["vi94"] = [metrics(vi, mode + suffix) for suffix in ("_43", "_44")]
    print(json.dumps(report))


if __name__ == "__main__":
    main()
