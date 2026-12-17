"""Tạo file mẫu (PDF/DOCX/TXT) để test."""

import io
import unicodedata

from docx import Document as DocxDocument
from pypdf import PdfWriter
from reportlab.pdfgen import canvas

VIETNAMESE = "Tiếng Việt: Chuyện tình lãng mạn của cô gái và chàng trai."


def txt_bytes(text: str = VIETNAMESE, encoding: str = "utf-8") -> bytes:
    return text.encode(encoding)


def docx_bytes(paragraphs=("Tiêu đề tài liệu", VIETNAMESE), table=None, title=None) -> bytes:
    doc = DocxDocument()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table:
        t = doc.add_table(rows=len(table), cols=len(table[0]))
        for i, row in enumerate(table):
            for j, cell in enumerate(row):
                t.cell(i, j).text = cell
    if title:
        doc.core_properties.title = title
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def pdf_bytes(lines=("Hello PDF world", "Second line of text"), title=None) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    if title:
        c.setTitle(title)
    y = 800
    for line in lines:
        c.drawString(72, y, line)
        y -= 20
    c.showPage()
    c.save()
    return buf.getvalue()


def blank_pdf_bytes() -> bytes:
    """PDF không có text, giống PDF scan."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.showPage()
    c.save()
    return buf.getvalue()


def encrypted_pdf_bytes(password: str = "secret") -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt(password)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def nfd(text: str) -> str:
    return unicodedata.normalize("NFD", text)
