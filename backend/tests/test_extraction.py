import pytest

from app.services.extraction import ExtractionError, extract, normalize_text
from tests import samples


def write(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data)
    return p


# ---- normalize_text


def test_normalize_composes_vietnamese_to_nfc():
    decomposed = samples.nfd("Tiếng Việt")
    assert decomposed != "Tiếng Việt"  # đảm bảo test có ý nghĩa
    assert normalize_text(decomposed) == "Tiếng Việt"


def test_normalize_strips_nul_and_control_chars():
    assert normalize_text("a\x00b\x07c\u200bd\ufeffe") == "abcde"


def test_normalize_whitespace_and_blank_lines():
    raw = "dòng 1  \r\n\r\n\r\n\r\n  dòng\u00a0 2\t\tx\x0cdòng 3"
    assert normalize_text(raw) == "dòng 1\n\ndòng 2 x\ndòng 3"


# ---- TXT


def test_txt_utf8(tmp_path):
    r = extract(write(tmp_path, "a.txt", samples.txt_bytes()), "txt")
    assert r.text == samples.VIETNAMESE
    assert r.metadata["encoding"] == "utf-8"
    assert r.title == samples.VIETNAMESE  # dòng đầu làm tiêu đề


def test_txt_with_bom_and_utf16(tmp_path):
    bom = b"\xef\xbb\xbf" + samples.txt_bytes()
    assert extract(write(tmp_path, "b.txt", bom), "txt").text == samples.VIETNAMESE
    u16 = samples.VIETNAMESE.encode("utf-16")  # có BOM
    assert extract(write(tmp_path, "c.txt", u16), "txt").text == samples.VIETNAMESE


def test_txt_legacy_encoding_fallback(tmp_path):
    text = "Ça va très bien, merci beaucoup pour l'été dernier. " * 20
    r = extract(write(tmp_path, "d.txt", text.encode("cp1252")), "txt")
    assert "très bien" in r.text and "été" in r.text


def test_empty_after_normalization_is_error(tmp_path):
    with pytest.raises(ExtractionError):
        extract(write(tmp_path, "e.txt", b"   \n\n  \t "), "txt")


# ---- DOCX


def test_docx_text_table_and_title(tmp_path):
    data = samples.docx_bytes(
        paragraphs=("Đoạn đầu", "Đoạn hai"),
        table=[["Tên", "Thể loại"], ["Sách A", "Romance"]],
        title="Tên trong thuộc tính",
    )
    r = extract(write(tmp_path, "a.docx", data), "docx")
    assert "Đoạn đầu" in r.text and "Đoạn hai" in r.text
    assert "Sách A | Romance" in r.text
    assert r.title == "Tên trong thuộc tính"


def test_docx_corrupt(tmp_path):
    with pytest.raises(ExtractionError):
        extract(write(tmp_path, "bad.docx", b"PK\x03\x04 not really a docx"), "docx")


# ---- PDF


def test_pdf_text_and_title(tmp_path):
    r = extract(write(tmp_path, "a.pdf", samples.pdf_bytes(title="Sách mẫu")), "pdf")
    assert "Hello PDF world" in r.text
    assert r.title == "Sách mẫu"
    assert r.metadata["pages"] == 1


def test_pdf_without_text_suggests_ocr(tmp_path):
    with pytest.raises(ExtractionError, match="OCR"):
        extract(write(tmp_path, "scan.pdf", samples.blank_pdf_bytes()), "pdf")


def test_pdf_password_protected(tmp_path):
    with pytest.raises(ExtractionError, match="mật khẩu"):
        extract(write(tmp_path, "enc.pdf", samples.encrypted_pdf_bytes()), "pdf")


def test_pdf_corrupt(tmp_path):
    with pytest.raises(ExtractionError):
        extract(write(tmp_path, "bad.pdf", b"%PDF-1.4 garbage garbage"), "pdf")


def test_long_text_is_truncated(tmp_path, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "max_text_chars", 50)
    r = extract(write(tmp_path, "long.txt", ("từ " * 100).encode()), "txt")
    assert len(r.text) == 50
    assert r.metadata["truncated"] is True


@pytest.mark.parametrize("junk", ["untitled", "Microsoft Word - bao_cao.docx", "Document1"])
def test_junk_metadata_title_falls_back_to_first_line(tmp_path, junk):
    r = extract(write(tmp_path, "j.pdf", samples.pdf_bytes(title=junk)), "pdf")
    assert r.title == "Hello PDF world"
