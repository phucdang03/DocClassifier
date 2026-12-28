"""Trích xuất và chuẩn hóa text từ PDF / DOCX / TXT.

Module này không đụng tới database hay HTTP: nhận đường dẫn file, trả về kết quả.
Mọi lỗi "dự kiến được" (file hỏng, PDF scan, PDF có mật khẩu...) được báo bằng
ExtractionError với thông điệp hiển thị được cho người dùng.
"""

import logging
import os
import re
import subprocess
import time
import unicodedata
import zipfile
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

import charset_normalizer
from docx import Document as DocxDocument
from docx.table import Table
from pypdf import PdfReader

logger = logging.getLogger(__name__)

MAX_DOCX_UNCOMPRESSED = 100 * 1024 * 1024  # chống zip bomb
MAX_TITLE_LEN = 200


class ExtractionError(Exception):
    """Lỗi có thể hiển thị trực tiếp cho người dùng."""


@dataclass
class ExtractionResult:
    text: str
    title: str | None = None
    metadata: dict = field(default_factory=dict)


# ---------------------------------------------------------------- chuẩn hóa

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0e-\x1f\x7f-\x9f\u200b\ufeff\u00ad]")
_SPACES = re.compile(r"[ \t]+")
_BLANK_LINES = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    # NFC rất quan trọng với tiếng Việt: "ế" có thể là 1 ký tự hoặc "e"+dấu rời,
    # nếu không gộp thì cùng một từ sẽ thành hai token khác nhau khi vector hóa.
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x0b", "\n").replace("\x0c", "\n")  # dấu ngắt trang
    text = text.replace("\u00a0", " ")
    text = _CONTROL_CHARS.sub("", text)  # gồm cả NUL: PostgreSQL không lưu được \x00
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _BLANK_LINES.sub("\n\n", text)
    return text.strip()


def _first_line(text: str) -> str | None:
    for line in text.split("\n"):
        if line:
            return line[:MAX_TITLE_LEN]
    return None


# Tiêu đề rác do phần mềm tạo file tự điền, vd "untitled", "Microsoft Word - abc.docx"
_JUNK_TITLE = re.compile(
    r"^(untitled|unknown|document\d*|slide \d+)$|^microsoft (word|powerpoint|excel) - ",
    re.IGNORECASE,
)


def _clean_title(value: str | None) -> str | None:
    if not value:
        return None
    value = normalize_text(value).replace("\n", " ").strip()
    if not value or _JUNK_TITLE.search(value):
        return None
    return value[:MAX_TITLE_LEN]


# ---------------------------------------------------------------- từng định dạng


def ocr_page(path, page):
    # Bound raster size even for unusually large PDF page dimensions.
    try:
        image = subprocess.run(
            [
                "pdftoppm",
                "-f",
                str(page),
                "-l",
                str(page),
                "-singlefile",
                "-scale-to",
                "2400",
                "-gray",
                str(path.resolve()),
            ],
            capture_output=True,
            timeout=15,
            check=True,
        )
        text = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "vie", "--psm", "6"],
            input=image.stdout,
            capture_output=True,
            timeout=25,
            check=True,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
        return normalize_text(text.stdout.decode("utf8"))
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        raise ExtractionError(
            f"OCR trang {page} thất bại. Kiểm tra Poppler và Tesseract vie."
        ) from exc


def _extract_pdf(
    path: Path | BytesIO, *, max_pages: int, max_chars: int, ocr_seconds: float | None
) -> tuple[str, str | None, dict]:
    reader = PdfReader(path)
    if reader.is_encrypted:
        # nhiều PDF "mã hóa" thật ra mở được bằng mật khẩu rỗng
        if not reader.decrypt(""):
            raise ExtractionError("PDF được bảo vệ bằng mật khẩu, không đọc được")

    total_pages = len(reader.pages)
    pages_read = min(total_pages, max_pages)
    parts: list[str] = []
    size = 0
    ocr_pages = []
    unreadable = []
    deadline = time.monotonic() + (ocr_seconds or 0)
    for number, page in enumerate(reader.pages[:pages_read], 1):
        page_text = page.extract_text() or ""
        if ocr_seconds is not None and not normalize_text(page_text):
            if time.monotonic() > deadline:
                raise ExtractionError("OCR vượt thời gian cho phép, hãy chia nhỏ PDF.")
            ocr_pages.append(number)
            page_text = ocr_page(path, number)
            if not page_text:
                unreadable.append(number)
        parts.append(page_text)
        size += len(page_text)
        if size > max_chars * 2:  # đã đủ nhiều, khỏi đọc tiếp
            break

    info = reader.metadata
    title = _clean_title(info.title) if info else None
    meta = {"pages": total_pages, "pages_read": len(parts)}
    if ocr_pages:
        meta.update(ocr_pages=ocr_pages, unreadable_pages=unreadable, ocr_language="vie")
    if len(parts) < total_pages:
        meta["truncated"] = True
    if info and info.author:
        meta["author"] = _clean_title(info.author)
    # Page offsets refer to normalized Unicode text, not PDF bytes.
    spans = []
    offset = 0
    pages = []
    for number, part in enumerate(parts, 1):
        page = normalize_text(part)
        if page:
            spans.append([offset, number])
            pages.append(page)
            offset += len(page) + 2
    meta["page_starts"] = spans
    return "\n\n".join(pages), title, meta


def _extract_docx(path: Path | BytesIO) -> tuple[str, str | None, dict]:
    try:
        with zipfile.ZipFile(path) as zf:
            if sum(i.file_size for i in zf.infolist()) > MAX_DOCX_UNCOMPRESSED:
                raise ExtractionError("File DOCX giải nén ra quá lớn")
    except zipfile.BadZipFile:
        raise ExtractionError("File DOCX bị hỏng")

    doc = DocxDocument(str(path) if isinstance(path, Path) else path)
    lines: list[str] = []
    # iter_inner_content giữ đúng thứ tự đoạn văn và bảng trong tài liệu
    for block in doc.iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    lines.append(" | ".join(cells))
        else:
            lines.append(block.text)

    props = doc.core_properties
    title = _clean_title(props.title)
    meta = {}
    if props.author:
        meta["author"] = _clean_title(props.author)
    return "\n".join(lines), title, meta


def _extract_txt(data: bytes) -> tuple[str, str | None, dict]:
    if data.startswith(b"\xef\xbb\xbf"):
        encoding = "utf-8-sig"
    elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
        encoding = "utf-16"
    else:
        encoding = "utf-8"

    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        best = charset_normalizer.from_bytes(data).best()
        if best is None:
            raise ExtractionError("Không nhận diện được bảng mã của file văn bản")
        encoding, text = best.encoding, str(best)
    return text, None, {"encoding": encoding}


def extract(path: Path, file_type: str) -> ExtractionResult:
    from app.core.config import settings

    return _parse(
        path,
        file_type,
        settings.max_pdf_pages,
        settings.max_text_chars,
        min(600, settings.extraction_timeout_seconds * 0.8),
    )


def extract_bytes(data: bytes, file_type: str) -> ExtractionResult:
    """Local preview. No server configuration, external OCR or temporary files."""
    return _parse(BytesIO(data), file_type, 50, 24000, None)


def _parse(
    path: Path | BytesIO, file_type: str, max_pages: int, max_chars: int, ocr_seconds: float | None
) -> ExtractionResult:
    try:
        if file_type == "pdf":
            raw_text, title, meta = _extract_pdf(
                path, max_pages=max_pages, max_chars=max_chars, ocr_seconds=ocr_seconds
            )
        elif file_type == "docx":
            raw_text, title, meta = _extract_docx(path)
        elif file_type == "txt":
            raw_text, title, meta = _extract_txt(
                path.read_bytes() if isinstance(path, Path) else path.getvalue()
            )
        else:
            raise ExtractionError("Định dạng không hỗ trợ")
    except ExtractionError:
        raise
    except Exception as exc:  # thư viện parse ném đủ loại lỗi với file hỏng
        if isinstance(path, Path):
            logger.exception("Lỗi trích xuất %s (%s)", path.name, file_type)
        raise ExtractionError(
            f"Không đọc được file {file_type.upper()} (file có thể bị hỏng)"
        ) from exc

    text = normalize_text(raw_text)
    if not text:
        hint = " (có thể là PDF scan hoặc ảnh, cần OCR)" if file_type == "pdf" else ""
        raise ExtractionError(f"Không trích xuất được nội dung văn bản{hint}")

    if len(text) > max_chars:
        text = text[:max_chars]
        meta["truncated"] = True

    if meta.get("ocr_pages"):
        from hashlib import sha256

        meta["text_revision"] = sha256(text.encode()).hexdigest()
    meta["char_count"] = len(text)
    meta["word_count"] = len(text.split())
    return ExtractionResult(text=text, title=title or _first_line(text), metadata=meta)
