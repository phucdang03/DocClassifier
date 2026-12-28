"""Offline Vietnamese benchmark. Run as python -m app.scripts.benchmark_vi from backend."""

import argparse
import csv
import hashlib
import json
import random
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from app.docclassifier_core.inference import feature_probabilities
from app.ml.training import fit
from app.schemas.training import TrainConfig

HASHES = {
    "train": "620e4022a6a364c5c5178bfbb562b464b7c6780ac594a9581e97dc8b984bbadc",
    "test": "2596ea9cea3a8ef257af231bc1a8dfebf87de864d48ff10dca9ccca2698662b4",
}


def key(text):
    normalized = " ".join(unicodedata.normalize("NFC", text).casefold().split())
    return hashlib.sha256(normalized[:300].encode()).hexdigest()


def news(path):
    seen = set()
    rng = random.Random(42)
    for part in ["train", "test"]:
        file = path / (part + ".csv")
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != HASHES[part]:
                raise ValueError(f"Bad SHA256 for {part}")
        pool = defaultdict(list)
        with file.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                text = row["text"].strip()
                k = key(text)
                if len(text) < 300 or k in seen:
                    continue
                seen.add(k)
                pool[row["label"]].append(text)
        if len(pool) != 10:
            raise ValueError("Expected 10 VNTC labels")
        for label in sorted(pool):
            for i, text in enumerate(rng.sample(pool[label], 380 if part == "train" else 150)):
                split = "validation" if part == "train" and i >= 300 else part
                yield dict(split=split, text=text, labels=[label])


def score(bundle, rows):
    x = bundle["vectorizer"].transform([r["text"] for r in rows])
    prob = feature_probabilities(bundle, x)
    prob[x.getnnz(axis=1) == 0] = -1
    return prob


def metrics(y, p):
    return dict(
        micro=float(f1_score(y, p, average="micro", zero_division=0)),
        macro=float(f1_score(y, p, average="macro", zero_division=0)),
        precision=float(precision_score(y, p, average="micro", zero_division=0)),
        recall=float(recall_score(y, p, average="micro", zero_division=0)),
        exact=float(accuracy_score(y, p)),
        empty=int((p.sum(axis=1) == 0).sum()),
        per_label=f1_score(y, p, average=None, zero_division=0).tolist(),
    )


def run(rows):
    if len({key(r["text"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate prefix")
    labels = sorted({s for r in rows if r["split"] == "train" for s in r["labels"]})
    parts = {s: [] for s in ("train", "validation", "test")}
    for r in rows:
        parts[r["split"]].append(
            dict(
                text=r["text"],
                labels=[dict(label_id=labels.index(s) + 1, name=s) for s in r["labels"]],
            )
        )

    def truth(part):
        return np.array([[s in r["labels"] for s in labels] for r in rows if r["split"] == part])

    y = truth("validation")
    grid = []
    best = None
    for n in [2, 1]:
        for c in [1.0, 4.0]:
            for balanced in [True, False]:
                cfg = TrainConfig(ngram_max=n, c=c, balanced=balanced)
                model, info = fit(dict(train=parts["train"], validation=[], test=[]), cfg)
                if info["unconverged_label_ids"]:
                    raise RuntimeError("Did not converge")
                if cfg == TrainConfig():
                    baseline = model
                prob = score(model, parts["validation"])
                for t in [0.5, 0.35, 0.4, 0.45, 0.55, 0.6, 0.65]:
                    p = prob >= t
                    f = float(f1_score(y, p, average="micro", zero_division=0))
                    config = {**cfg.model_dump(), "threshold": t}
                    grid.append(dict(config=config, validation_micro=f))
                    rank = (f, -abs(t - 0.5))
                    if best is None or rank > best[0]:
                        best = (rank, model, config)
    y = truth("test")
    result = dict(labels=labels, sizes={k: len(v) for k, v in parts.items()}, grid=grid)
    for name, model, config in [
        ("baseline", baseline, TrainConfig().model_dump()),
        ("candidate", best[1], best[2]),
    ]:
        prob = score(model, parts["test"])
        p = prob >= config["threshold"]
        result[name] = dict(
            config=config,
            metrics=metrics(y, p),
            no_features=int((prob[:, 0] < 0).sum()),
        )
        if len(rows) <= 100:
            result[name]["predictions"] = [
                [s for s, b in zip(labels, row, strict=True) if b] for row in p
            ]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vntc", type=Path)
    parser.add_argument("--vi", type=Path, default=Path("tests/fixtures/vi94.jsonl"))
    args = parser.parse_args()
    if args.vntc:
        rows = list(news(args.vntc))
    else:
        rows = [json.loads(line) for line in args.vi.read_text(encoding="utf8").splitlines()]
    print(json.dumps(run(rows), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
