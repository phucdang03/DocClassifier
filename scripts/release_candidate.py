"""Create a source candidate from committed files only. Never publish or tag."""

import argparse
import hashlib
import json
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def validate(names):
    required = {
        "README.md",
        "CHANGELOG.md",
        "compose.production.yml",
        "backend/alembic/versions/0011_account_security.py",
        "backend/alembic/versions/0012_privacy.py",
        "backend/alembic/versions/0013_contributions.py",
        "backend/alembic/versions/0014_personal_sets.py",
        "backend/alembic/versions/0015_library.py",
        "backend/alembic/versions/0016_lifecycle.py",
        "backend/alembic/versions/0017_jobs.py",
        "backend/alembic/versions/0018_analysis.py",
        "backend/alembic/versions/0019_chunks.py",
        "backend/alembic/versions/0020_plans.py",
        "frontend/package-lock.json",
    }
    if missing := required.difference(names):
        raise ValueError(f"Missing release files: {sorted(missing)}")
    for name in names:
        path = PurePosixPath(name.lower())
        if (
            path.name.startswith(".env")
            and name != ".env.example"
            or path.suffix in {".dump", ".key", ".pem", ".joblib", ".sqlite", ".db", ".log", ".pfx"}
            or set(path.parts) & {"node_modules", ".venv", "__pycache__"}
            or (name.startswith(("backend/data/", "backend/storage/")) and path.name != ".gitkeep")
        ):
            raise ValueError(f"Unexpected release file: {name}")


def package(destination):
    if destination.resolve().is_relative_to(ROOT):
        raise ValueError("Use a directory outside the checkout")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    destination.mkdir(parents=True, exist_ok=False)
    prefix = f"DocClassifier-{sha[:12]}"
    archive = destination / (prefix + ".tar.gz")
    subprocess.run(
        [
            "git",
            "archive",
            "--format=tar.gz",
            "--prefix=" + prefix + "/",
            "--output=" + str(archive.resolve()),
            sha,
        ],
        cwd=ROOT,
        check=True,
    )
    try:
        with tarfile.open(archive) as stream:
            validate({item.name.removeprefix(prefix + "/") for item in stream if not item.isdir()})
    except Exception:
        archive.unlink()
        raise
    with archive.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    (destination / "SHA256SUMS").write_text(
        f"{checksum}  {archive.name}\n", encoding="ascii", newline="\n"
    )
    manifest = dict(
        project="DocClassifier",
        target="1.0.0",
        status="candidate",
        commit=sha,
        schema="0020",
        archive=archive.name,
        sha256=checksum,
    )
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="ascii"
    )
    print(json.dumps(manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
