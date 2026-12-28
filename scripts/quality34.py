"""Score the actual standalone script on synthetic Vietnamese examples."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "marketplace/doc-classifier/scripts/preview.py"


def evaluate(script=SCRIPT, match="phrase", broad=False):
    if broad:
        rows = [
            json.loads(line)
            for line in (HERE.parent / "backend/tests/fixtures/vi94.jsonl")
            .read_text(encoding="utf8")
            .splitlines()
        ]
        data = dict(
            labels=sorted({n for row in rows if row["split"] == "train" for n in row["labels"]}),
            cases=[(row["text"], row["labels"]) for row in rows if row["split"] == "test"],
        )
    else:
        data = json.loads((HERE / "fixtures/vi34.json").read_text(encoding="utf8"))
    cases = data["cases"]
    with tempfile.TemporaryDirectory() as folder:
        truth = {}
        for i, (text, names) in enumerate(cases):
            path = Path(folder) / f"{i:03}.txt"
            path.write_text(text, encoding="utf8")
            truth[path.name] = set(names)
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                str(script),
                folder,
                "--match=" + match,
                *["--label=" + name for name in data["labels"]],
            ],
            check=True,
            capture_output=True,
            timeout=30,
        )
        items = json.loads(result.stdout)["items"]
    if len(items) != len(truth) or {r["file"] for r in items} != set(truth):
        raise ValueError("Incomplete report")
    exact = tp = fp = fn = false_alarms = 0
    misses = []
    hit = 0
    for item in items:
        expected = truth[item["file"]]
        guessed = {s["name"] for s in item["suggestions"]}
        hit += bool(expected & guessed)
        exact += expected == guessed
        false_alarms += not expected and bool(guessed)
        tp += len(expected & guessed)
        fp += len(guessed - expected)
        fn += len(expected - guessed)
        if guessed != expected:
            misses.append(item["file"])
    return dict(
        total=len(items),
        hit=hit,
        exact=exact,
        false_alarms=false_alarms,
        negative_cases=sum(not x for x in truth.values()),
        tp=tp,
        fp=fp,
        fn=fn,
        micro_f1=round(2 * tp / (2 * tp + fp + fn), 4),
        mismatches=misses,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            {
                name: {m: evaluate(match=m, broad=broad) for m in ("phrase", "overlap")}
                for name, broad in (("vi34", False), ("vi94_test", True))
            },
            indent=2,
        )
    )
