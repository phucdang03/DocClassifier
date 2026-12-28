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
            entries[prefix + name] = src.read_text(encoding="utf-8").encode("utf-8")
    # Empty package markers avoid running application initialization in the skill.
    entries["scripts/app/__init__.py"] = b""
    for module in MODULES:
        entries[f"scripts/app/{module.split('/')[0]}/__init__.py"] = b""
    return write_zip(target, entries)


def build_marketplace(target: Path, root=ROOT):
    folder = root / "marketplace" / SKILL
    entries = {}
    for name in ("SKILL.md", "scripts/preview.py"):
        src = folder / name
        if src.resolve(strict=True) != src.absolute() or not src.is_file():
            raise ValueError(f"Unexpected source path {name}")
        data = src.read_text(encoding="utf-8").encode("utf-8")
        text = data.decode("utf-8")
        if "\x00" in text or len(data) > 20000:
            raise ValueError(f"Invalid text or size for {name}")
        if name.endswith(".py"):
            compile(text, name, "exec")
        elif (
            not text.startswith("---\nname: doc-classifier\ndescription: ") or "\n---\n" not in text
        ):
            raise ValueError("Invalid skill frontmatter")
        entries[name] = data
    return write_zip(target, entries)


def write_zip(target, entries):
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
    parser.add_argument("--marketplace", action="store_true")
    args = parser.parse_args()
    print((build_marketplace if args.marketplace else build)(args.output))
