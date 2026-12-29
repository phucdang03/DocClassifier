"""Run the packaged reader against disposable Office and PDF test files."""

import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from package_skill import ROOT, build_marketplace


def main():
    samples = runpy.run_path(str(ROOT / "backend/tests/samples.py"))
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        docs = base / "Tài liệu"
        docs.mkdir()
        archive = base / "test.zip"
        build_marketplace(archive)
        script = base / "temporary.py"
        with ZipFile(archive) as z:
            script.write_bytes(z.read("doc-classifier/scripts/preview.py"))
        (docs / "1.pdf").write_bytes(samples["pdf_bytes"](["Contract renewal"]))
        (docs / "2.docx").write_bytes(samples["docx_bytes"](["Hoa don dien tu"]))
        (docs / "3.txt").write_bytes("Thông báo học phí".encode("utf-16"))
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(script),
                str(docs),
                "--label=Contract",
                "--label=Hóa đơn",
                "--label=Học phí",
                "--label=Học bổng",
            ],
            capture_output=True,
            check=True,
            timeout=45,
        )
        items = json.loads(result.stdout)["items"]
        if [[h["name"] for h in row["suggestions"]] for row in items] != [
            ["Contract"],
            ["Hóa đơn"],
            ["Học phí"],
        ]:
            raise ValueError("Unexpected labels")
        print("PDF, DOCX and UTF-16 TXT passed")


if __name__ == "__main__":
    main()
