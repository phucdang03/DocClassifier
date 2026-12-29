"""Validate the candidate and write an offline readiness record. Never publish."""

import argparse
import hashlib
import json
import re
import tarfile
from pathlib import Path

from release_candidate import validate
from review28 import review

EXPECTED = dict(questions=16, exact=16, hits=12, extra=0, missed=0, grounded=12, abstained=6)


def verify(root, sha):
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Expected full commit SHA")
    manifest = json.loads((root / "manifest.json").read_text(encoding="ascii"))
    if manifest.get("commit") != sha:
        raise ValueError("Candidate commit mismatch")
    prefix = "DocClassifier-" + sha[:12]
    archive = root / (prefix + ".tar.gz")
    with archive.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    expected = dict(
        project="DocClassifier",
        target="1.0.0",
        status="candidate",
        commit=sha,
        schema="0020",
        archive=archive.name,
        sha256=checksum,
    )
    if expected != manifest:
        raise ValueError("Candidate manifest mismatch")
    if (root / "SHA256SUMS").read_text(encoding="ascii") != f"{checksum}  {archive.name}\n":
        raise ValueError("Candidate checksum mismatch")
    names = set()
    with tarfile.open(archive) as stream:
        for item in stream:
            if item.name == prefix and item.isdir():
                continue
            name = item.name.removeprefix(prefix + "/")
            if name == item.name or any(part in ("", ".", "..") for part in name.split("/")):
                raise ValueError("Unexpected archive path")
            if item.isdir():
                continue
            if not item.isfile() or name in names:
                raise ValueError("Unexpected archive entry")
            names.add(name)
        if stream.pax_headers.get("comment") != sha:
            raise ValueError("Git archive commit mismatch")
    validate(names)
    return checksum


def readiness(root, sha, evidence):
    checksum = verify(root, sha)
    if evidence.get("commit") != sha:
        raise ValueError("Quality results for a different commit")
    scores = evidence.get("classification", {})
    if set(scores) != {"discovery", "lexical", "lexical+history"}:
        raise ValueError("Missing classification controls")
    for score in scores.values():
        if (
            set(score) != {"total", "first", "exact", "empty", "tp", "fp", "fn"}
            or any(type(v) is not int or v < 0 for v in score.values())
            or score["total"] != 20
            or score["tp"] + score["fn"] != 32
            or max(score["exact"], score["first"]) + score["empty"] > 20
        ):
            raise ValueError("Invalid classification counts")
    history = scores["lexical+history"]
    direct = scores["lexical"]
    if (
        history["exact"] < 15
        or history["tp"] < 27
        or history["fp"] > 1
        or direct["exact"] < 16
        or direct["tp"] < 27
        or direct["fp"] > 0
    ):
        raise ValueError("vi94 regression")
    metrics = evidence.get("retrieval")
    if metrics != EXPECTED or any(type(v) is not int for v in metrics.values()):
        raise ValueError("Missing or failed synthetic quality checks")
    # The CI package deliberately contains no user evidence or production sign-off.
    result = review(sha, {}, {}, None)
    result.update(
        archive_verified=True, sha256=checksum, synthetic_retrieval=metrics, synthetic_vi94=scores
    )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("sha")
    parser.add_argument("metrics", type=Path)
    args = parser.parse_args()
    result = readiness(
        args.directory, args.sha, json.loads(args.metrics.read_text(encoding="utf8"))
    )
    with (args.directory / "readiness.json").open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
