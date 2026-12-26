"""TC28.1 technical control only. Never used as evidence of human participation."""

import json
import textwrap
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from docx import Document
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from app.services.discovery import rank
from app.services.extraction import ExtractionError, extract
from tests.test_ocr_quality import distance

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
KINDS = ("txt", "docx", "pdf", "scan")


def sample(directory, index, kind, text):
    ext = "pdf" if kind == "scan" else kind
    path = directory / f"sample{index}.{ext}"
    if kind == "txt":
        path.write_text(text, encoding="utf8")
    elif kind == "docx":
        doc = Document()
        doc.add_paragraph(text)
        doc.save(path)
    else:
        lines = textwrap.wrap(text, width=46)
        pdf = Canvas(str(path), pagesize=(800, 400))
        if kind == "pdf":
            pdf.setFont("Lab28", 20)
            for i, line in enumerate(lines):
                pdf.drawString(36, 340 - i * 36, line)
        else:
            img = Image.new("RGB", (2000, 1000), "white")
            ImageDraw.Draw(img).multiline_text(
                (70, 120),
                "\n".join(lines),
                font=ImageFont.truetype(FONT, 52),
                fill="black",
                spacing=24,
            )
            pdf.drawInlineImage(img, 0, 0, width=800, height=400)
        pdf.save()
    return path, ext


def test_formats(tmp_path):
    pdfmetrics.registerFont(TTFont("Lab28", FONT))
    raw = Path(__file__).with_name("fixtures") / "vi94.jsonl"
    rows = [json.loads(line) for line in raw.read_text(encoding="utf8").splitlines()]
    names = sorted({n for r in rows if r["split"] == "train" for n in r["labels"]})
    labels = [SimpleNamespace(id=i, name=n, description=None) for i, n in enumerate(names)]
    cases = [r for r in rows if r["split"] in ("validation", "test")]
    assert len(cases) == len({r["text"] for r in cases}) == 40
    outcomes = {k: Counter(hit3=0, miss=0, empty=0, error=0) for k in KINDS}
    errors = chars = changed = 0
    for i, row in enumerate(cases):
        kind = KINDS[i % 4]
        reference = row["text"]
        path, ext = sample(tmp_path, i, kind, reference)
        try:
            result = extract(path, ext)
        except ExtractionError:
            outcomes[kind]["error"] += 1
            continue
        text = " ".join(result.text.split())
        if kind == "scan":
            assert result.metadata["ocr_pages"] == [1]
            errors += distance(reference, text)
            chars += len(reference)
            changed += int(text != reference)
        else:
            assert text == " ".join(reference.split())
        guesses = {g["name"] for g in rank(text, labels)[:3]}
        outcome = (
            "empty" if not guesses else "hit3" if guesses.intersection(row["labels"]) else "miss"
        )
        outcomes[kind][outcome] += 1
    print(
        "TC28_FORMATS",
        json.dumps(
            dict(
                scope="synthetic",
                by_kind=outcomes,
                ocr_edits=errors,
                ocr_chars=chars,
                ocr_changed=changed,
            )
        ),
        flush=True,
    )
    assert all(sum(stats.values()) == 10 and not stats["error"] for stats in outcomes.values())
    assert chars > 0 and sum(stats["hit3"] for stats in outcomes.values()) > 0
