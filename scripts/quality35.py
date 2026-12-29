"""Run all three ranking modes against frozen public excerpts and synthetic cases."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from package_skill import ROOT, build_marketplace


def measure(script, folder, truth, model, mode):
    labels = sorted(set().union(*truth.values()))
    command = [
        sys.executable,
        "-I",
        "-B",
        str(script),
        str(folder),
        "--match",
        mode,
        *["--label=" + n for n in labels],
    ]
    if mode == "semantic":
        command.extend(["--e5-dir", str(model)])
    run = subprocess.run(command, capture_output=True, timeout=320)
    if run.returncode not in (0, 1):
        raise RuntimeError(run.stderr.decode(errors="replace")[:400])
    items = json.loads(run.stdout)["items"]
    if {row["file"] for row in items} != truth.keys() or len(items) != len(truth):
        raise ValueError("Incomplete batch")
    exact = first = hit = empty = tp = fp = fn = partial = 0
    for row in items:
        expected = truth[row["file"]]
        guesses = [vote["name"] for vote in row["suggestions"]]
        predicted = set(guesses)
        partial += row["partial"]
        exact += expected == predicted
        first += bool(guesses and guesses[0] in expected)
        hit += bool(expected & predicted)
        empty += not guesses
        tp += len(expected & predicted)
        fp += len(predicted - expected)
        fn += len(expected - predicted)
    return dict(
        total=len(items),
        top1=first,
        hit=hit,
        exact=exact,
        empty=empty,
        partial=partial,
        tp=tp,
        fp=fp,
        fn=fn,
        micro_f1=round(2 * tp / (2 * tp + fp + fn), 4),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--e5-dir", type=Path, required=True)
    parser.add_argument("--wiki", type=Path)
    args = parser.parse_args()
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        archive = base / "test.zip"
        build_marketplace(archive)
        script = base / "temporary.py"
        with ZipFile(archive) as z:
            script.write_bytes(z.read("doc-classifier/scripts/preview.py"))
        cases = {}
        for split in ("validation", "test"):
            folder = base / split
            folder.mkdir()
            truth = {}
            for line in (
                (ROOT / "backend/tests/fixtures/vi94.jsonl").read_text(encoding="utf8").splitlines()
            ):
                row = json.loads(line)
                if row["split"] == split:
                    name = f"{len(truth):03}.txt"
                    (folder / name).write_bytes(row["text"].encode())
                    truth[name] = set(row["labels"])
            cases[split] = (folder, truth)
        if args.wiki:
            truth = {}
            for src in json.loads(
                (ROOT / "scripts/fixtures/wiki35.json").read_text(encoding="utf8")
            ):
                name = src["file"]
                path = args.wiki / name
                if (
                    path.is_symlink()
                    or hashlib.sha256(path.read_bytes()).hexdigest() != src["sha256"]
                ):
                    raise ValueError("Public excerpt changed")
                truth[name] = {src["label"]}
            cases["wiki35"] = (args.wiki, truth)
        for name, (folder, truth) in cases.items():
            results[name] = {
                mode: measure(script, folder, truth, args.e5_dir, mode)
                for mode in ("phrase", "overlap", "semantic")
            }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
