"""TC17.3: measure real Vietnamese OCR in the Linux test image."""

import os
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.pdfgen import canvas

from app.services.extraction import extract


def distance(ref, text):
    row = list(range(len(text) + 1))
    for i, a in enumerate(ref, 1):
        nxt = [i]
        for j, b in enumerate(text, 1):
            nxt.append(min(nxt[-1] + 1, row[j] + 1, row[j - 1] + int(a != b)))
        row = nxt
    return row[-1]


@pytest.mark.parametrize("quality", ["clear", "degraded"])
def test_mixed_pdf(tmp_path, quality):
    font_file = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if not font_file.exists() and not os.environ.get("REQUIRE_VIE_OCR"):
        pytest.skip("Use the integration image with Vietnamese OCR")
    ref = "Hợp đồng thuê nhà tại Hà Nội"
    img = Image.new("RGB", (1600, 380), "white")
    ImageDraw.Draw(img).text(
        (80, 125), ref, font=ImageFont.truetype(str(font_file), 86), fill="black"
    )
    if quality == "degraded":
        img = img.resize((300, 71)).filter(ImageFilter.GaussianBlur(0.8))
    path = tmp_path / "mixed.pdf"
    pdf = canvas.Canvas(str(path), pagesize=(800, 500))
    pdf.drawString(40, 400, "Native first page")
    pdf.showPage()
    pdf.drawInlineImage(img, 0, 160, width=800, height=190)
    pdf.showPage()
    pdf.save()
    result = extract(path, "pdf")
    assert result.metadata["ocr_pages"] == [2]
    assert result.text.startswith("Native first page")
    actual = result.text.removeprefix("Native first page").strip()
    errors = distance(ref, actual)
    print(
        f"OCR_METRIC {quality} errors={errors} chars={len(ref)} CER={errors / len(ref):.4f}",
        flush=True,
    )
    if quality == "clear":
        assert errors / len(ref) < 0.35
