"""Offline CMU evaluation. Never writes corpus labels to the application database."""

import argparse
import hashlib
import json
import platform
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import sklearn

from app.ml.training import evaluate, fit, probabilities
from app.schemas.dataset import Build
from app.schemas.training import TrainConfig
from app.scripts.import_cmu_movies import (
    DEFAULT_GENRES,
    genre_counts,
    load_movies,
    resolve_genres,
    select_movies,
)
from app.services.datasets import assign_splits
from app.services.model_loader import _deserialize


def timings(bundle, texts):
    # Same file read, SHA-256 and inference on both paths. Only deserialization differs.
    with TemporaryDirectory() as directory:
        path = Path(directory) / "benchmark.joblib"
        joblib.dump(bundle, path, compress=3)
        digest = hashlib.sha256(path.read_bytes()).digest()
        result = {"artifact_bytes": path.stat().st_size, "iterations": len(texts)}
        reference = []
        for mode, loader in (("uncached", _deserialize.__wrapped__), ("cached", _deserialize)):
            _deserialize.cache_clear()
            loader(path.read_bytes())
            durations = []
            for i, text in enumerate(texts):
                start = time.perf_counter()
                raw = path.read_bytes()
                if hashlib.sha256(raw).digest() != digest:
                    raise ValueError("Artifact changed")
                loaded = loader(raw)
                scores = probabilities(loaded, [text])
                durations.append((time.perf_counter() - start) * 1000)
                if mode == "uncached":
                    reference.append(scores)
                else:
                    np.testing.assert_array_equal(reference[i], scores)
            result[mode] = {
                "median_ms": float(np.median(durations)),
                "p95_ms": float(np.percentile(durations, 95)),
            }
        _deserialize.cache_clear()
        return result


def choose_threshold(bundle, validation):
    """Pick a global threshold on validation only. Prefer the default in a tie."""
    scores = probabilities(bundle, [r["text"] for r in validation])
    ids = bundle["label_ids"]
    targets = [{label["label_id"] for label in r["labels"]} for r in validation]
    truth = np.array([[key in row for key in ids] for row in targets])
    positives = sum(map(len, targets))
    grid = []
    for step in range(4, 17):
        threshold = step / 20
        chosen = scores >= threshold
        hits = int(np.count_nonzero(truth & chosen))
        denominator = positives + int(chosen.sum())
        grid.append(
            dict(threshold=threshold, f1_micro=2 * hits / denominator if denominator else 0.0)
        )
    best = max(grid, key=lambda row: (row["f1_micro"], -abs(row["threshold"] - 0.5)))
    return best["threshold"], grid


def run(source: Path, limit: int, seed: int):
    movies = load_movies(source, min_chars=200)
    mapping, warnings = resolve_genres(
        list(DEFAULT_GENRES), genre_counts(movies), strict=False, min_count=30
    )
    selected = select_movies(
        movies, mapping, include_unlabeled=False, limit=limit or None, seed=seed
    )
    ids = {name: i for i, name in enumerate(dict.fromkeys(mapping.values()), 1)}
    assignments = assign_splits(((m.wiki_id, m.summary) for m in selected), Build(seed=seed))
    splits = {"train": [], "validation": [], "test": []}
    for m in selected:
        splits[assignments[m.wiki_id]].append(
            dict(text=m.summary, labels=[dict(label_id=ids[name], name=name) for name in m.labels])
        )
    if not splits["test"] or not splits["validation"]:
        raise ValueError("Not enough validation or test samples")
    config = TrainConfig()
    start = time.perf_counter()
    bundle, metrics = fit(splits, config)
    elapsed = time.perf_counter() - start
    threshold, grid = choose_threshold(bundle, splits["validation"])
    tuned = evaluate({**bundle, "threshold": threshold}, splits["test"])
    return dict(
        python=platform.python_version(),
        sklearn=sklearn.__version__,
        seed=seed,
        matched_movies=len(movies),
        selected=len(selected),
        labels=ids,
        warnings=warnings,
        config=config.model_dump(),
        fit_and_evaluate_seconds=elapsed,
        metrics=metrics,
        threshold_search=dict(validation=grid, selected=threshold, test=tuned),
        local_inference=timings(bundle, [r["text"] for r in splits["test"][:30]]),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/MovieSummaries.tar.gz"))
    parser.add_argument("--limit", type=int, default=5000, help="0 uses every eligible summary")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.limit < 0 or args.seed < 0:
        parser.error("limit and seed must be nonnegative")
    result = run(args.source, args.limit, args.seed)
    if args.source.is_file():
        with args.source.open("rb") as f:
            result["source_sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
