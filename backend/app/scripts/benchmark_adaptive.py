"""Offline comparison on synthetic vi94 and optional hash-checked S35 excerpts."""

import argparse
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from app.services import adaptive, discovery, e5

ROOT = Path(__file__).resolve().parents[2]


def benchmark(rows, encoder, public=False, *, use_phrases=True, use_precision=True):
    names = sorted({name for _, labels, _ in rows for name in labels})
    labels = [SimpleNamespace(id=i, name=name, description=None) for i, name in enumerate(names)]
    group = SimpleNamespace(owner_id=1)
    results = {}
    for i, (text, truth, split) in enumerate(rows):
        if split != "test":
            continue
        history = [
            (t, [names.index(n) for n in tags])
            for j, (t, tags, s) in enumerate(rows)
            if i != j and (public or s == "train")
        ][:40]

        @lru_cache(maxsize=8)
        def cached(batch):
            return encoder(list(batch))

        def encode(batch):
            return cached(tuple(batch))

        modes = {"discovery": [h["name"] for h in discovery.rank(text, labels)]}
        for mode, embed in [("lexical", None), ("e5", encode)]:
            if embed and not encoder:
                continue
            for suffix, examples in [("", None), ("+history", history)]:
                data = adaptive.suggest(
                    None,
                    group,
                    text,
                    labels,
                    embed,
                    examples,
                    use_phrases=use_phrases,
                    use_precision=use_precision,
                )
                if "encoder_error" in data["unavailable"]:
                    raise RuntimeError("E5 unavailable")
                modes[mode + suffix] = [h["name"] for h in data["matches"]]
        for mode, guesses in modes.items():
            counts = results.setdefault(
                mode, dict(total=0, first=0, exact=0, empty=0, tp=0, fp=0, fn=0)
            )
            counts["total"] += 1
            counts["first"] += bool(guesses and guesses[0] in truth)
            counts["exact"] += set(guesses) == set(truth)
            counts["empty"] += not guesses
            counts["tp"] += len(set(guesses) & set(truth))
            counts["fp"] += len(set(guesses) - set(truth))
            counts["fn"] += len(set(truth) - set(guesses))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--e5-dir", type=Path)
    parser.add_argument("--wiki-dir", type=Path)
    args = parser.parse_args()
    encoder = e5.load(args.e5_dir) if args.e5_dir else None
    fixture = ROOT / "tests/fixtures/vi94.jsonl"
    rows = [
        (r["text"], r["labels"], r["split"])
        for r in map(json.loads, fixture.read_text(encoding="utf8").splitlines())
    ]
    print("vi94", json.dumps(benchmark(rows, encoder)), flush=True)
    if args.wiki_dir:
        manifest = ROOT.parent / "scripts/fixtures/wiki35.json"
        rows = []
        for item in json.loads(manifest.read_text(encoding="utf8")):
            raw = (args.wiki_dir / item["file"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != item["sha256"]:
                raise ValueError(item["file"])
            rows.append((raw.decode(), [item["label"]], "test"))
        print("wiki35", json.dumps(benchmark(rows, encoder, public=True)))


if __name__ == "__main__":
    main()
