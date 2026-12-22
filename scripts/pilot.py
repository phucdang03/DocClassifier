"""TC18.3. Aggregate anonymous trial records. Never read document contents."""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

PERSON = "person,upload,confirm,find,independent"
FILE = "file,permitted,kind,expected,first,second,third,error"


def rows(path, header):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != header.split(","):
            raise ValueError("Incorrect CSV header")
        records = list(reader)
    seen = set()
    for i, row in enumerate(records, 2):
        if (
            len(row) != len(header.split(","))
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", row[0])
            or row[0].lower() in seen
        ):
            raise ValueError(f"Invalid or duplicate ID / column count on line {i}")
        seen.add(row[0].lower())
    return records


def score(people, files):
    if len(people) != 5 or not 30 <= len(files) <= 50:
        raise ValueError("Expected five people and 30–50 unique documents")
    completed = 0
    for _, *values in people:
        if not set(values) <= {"0", "1"}:
            raise ValueError("Use 0 or 1 for task results")
        completed += int(all(v == "1" for v in values))
    stats = Counter()
    types = {}
    errors = Counter()
    for _, allowed, kind, expected, a, b, c, error in files:
        if allowed != "1" or kind not in ("pdf", "scan", "docx", "txt"):
            raise ValueError("Missing permission or unknown file type")
        truth = expected.split("|")
        guesses = [x for x in [a, b, c] if x]
        if (
            any(not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", x) for x in truth + guesses)
            or guesses != [a, b, c][: len(guesses)]
            or len(set(guesses)) != len(guesses)
        ):
            raise ValueError("Use distinct label IDs in rank order")
        if error:
            if guesses or error not in ("upload", "extraction", "ocr", "timeout", "other"):
                raise ValueError("Provide either predictions or one error code")
            errors[error] += 1
            outcome = "error"
        elif not guesses:
            outcome = "empty"
        else:
            outcome = "hit3" if set(truth).intersection(guesses) else "miss"
        stats[outcome] += 1
        types.setdefault(kind, Counter())[outcome] += 1
    return dict(
        completed=completed,
        participants=5,
        meets_task_goal=completed >= 4,
        files=len(files),
        outcomes={k: stats[k] for k in ["hit3", "miss", "empty", "error"]},
        hit3_percent=round(100 * stats["hit3"] / len(files), 2),
        by_kind=types,
        errors=errors,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("people", type=Path)
    parser.add_argument("files", type=Path)
    args = parser.parse_args()
    report = score(rows(args.people, PERSON), rows(args.files, FILE))
    print(json.dumps(report))
    if not report["meets_task_goal"]:
        raise SystemExit(1)
