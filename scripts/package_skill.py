"""Build the DocClassifier skill from explicit source paths only."""

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = "doc-classifier"
ASSETS = (
    "SKILL.md",
    "README.md",
    "requirements.txt",
    "examples/inbox/contract.txt",
    "examples/inbox/scholarship.txt",
    "examples/train.jsonl",
    "scripts/run.py",
)
MODULES = (
    "docclassifier_core/inference.py",
    "docclassifier_core/planning.py",
    "ml/training.py",
    "schemas/training.py",
    "scripts/local_model.py",
    "scripts/local_preview.py",
    "services/discovery.py",
    "services/extraction.py",
)


def build(target: Path, root=ROOT):
    entries = {}
    for base, prefix, names in (
        (root / "skills" / SKILL, "", ASSETS),
        (root / "backend/app", "scripts/app/", MODULES),
    ):
        for name in names:
            src = base / name
            if src.resolve(strict=True) != src.absolute() or not src.is_file():
                raise ValueError(f"Unexpected source path {name}")
            entries[prefix + name] = src.read_bytes()
    # Empty package markers avoid running application initialization in the skill.
    entries["scripts/app/__init__.py"] = b""
    for module in MODULES:
        entries[f"scripts/app/{module.split('/')[0]}/__init__.py"] = b""
    with ZipFile(target, "x") as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(f"{SKILL}/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)
    return hashlib.sha256(target.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    print(build(parser.parse_args().output))
