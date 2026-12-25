"""TC21.3. One isolated Linux process per engine. Dev determines cutoff before test."""

import argparse
import hashlib
import json
import resource
from pathlib import Path
from time import perf_counter

import numpy as np

from app.services import e5, retrieval


def metrics(rows, cut):
    known = [(label, best, s) for label, best, s in rows if label is not None]
    accepted = [label == best for label, best, s in known if s >= cut]
    rejected = [s < cut for label, _, s in rows if label is None]
    correct = sum(accepted)
    total = len(accepted) + len(rejected) - sum(rejected)
    return dict(
        precision=round(correct / max(total, 1), 4),
        coverage=len(accepted) / len(known),
        rejection=sum(rejected) / len(rejected),
        correct=correct,
        accepted=total,
        balanced=(correct / len(known) + sum(rejected) / len(rejected)) / 2,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["tfidf", "e5", "hybrid"])
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()
    raw = Path("tests/fixtures/search21.json").read_bytes()
    data = json.loads(raw)
    docs = [" ".join(row) for row in data["passages"]]
    if args.engine != "tfidf":
        encode = e5.load(args.model)
        index = encode(["passage: " + d for d in docs])
    if args.engine != "e5":
        lexical = retrieval.lexical(docs)

    def measure(split):
        times = []
        rows = []
        for label, query in data[split]:
            start = perf_counter()
            if args.engine != "tfidf":
                semantic = index @ encode(["query: " + query])[0]
            if args.engine == "tfidf":
                scores = lexical(query)
            elif args.engine == "e5":
                scores = semantic
            else:
                scores = retrieval.hybrid(lexical(query), semantic)
            best = int(scores.argmax())
            rows.append((label, best, float(scores[best])))
            times.append((perf_counter() - start) * 1000)
        return rows, round(float(np.percentile(times, 95)), 2)

    dev, _ = measure("dev")
    cut = max([x / 100 for x in range(101)], key=lambda x: (metrics(dev, x)["balanced"], x))
    test, p95 = measure("test")
    print(
        json.dumps(
            dict(
                sha256=hashlib.sha256(raw).hexdigest(),
                engine=args.engine,
                cut=cut,
                p95_ms=p95,
                peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                **metrics(test, cut),
            )
        )
    )


if __name__ == "__main__":
    main()
