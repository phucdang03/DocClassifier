"""Vietnamese literal phrase matching with snippets bounded in the database."""

import re
import unicodedata

from sqlalchemy import case, func, or_, select

from app.models.document import Document, DocumentContent
from app.models.document_label import DocumentLabel

VOWELS = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
SOURCE = VOWELS + VOWELS.upper() + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TARGET = "".join(unicodedata.normalize("NFD", c.lower().replace("đ", "d"))[0] for c in SOURCE)
FOLD = str.maketrans(SOURCE, TARGET)


def clean(value):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", value))


def search_clause(db, query):
    # Preserve one character per position so excerpts retain the original accents.
    needle = clean(query).strip().translate(FOLD)
    if db.get_bind().dialect.name == "sqlite":
        conn = db.connection().connection.driver_connection
        conn.create_function("library_clean", 1, lambda s: clean(s or ""))
        conn.create_function("library_fold", 1, lambda s: s.translate(FOLD))
        normalize = func.library_clean
        fold = func.library_fold
        locate = func.instr
    else:

        def normalize(value):
            return func.regexp_replace(func.normalize(value), r"\s+", " ", "g")

        def fold(value):
            return func.translate(value, SOURCE, TARGET)

        locate = func.strpos
    body = normalize(DocumentContent.text)
    pos = locate(fold(body), needle)
    match = or_(locate(fold(normalize(Document.filename)), needle) > 0, pos > 0)
    start = case((pos > 55, pos - 55), else_=1)
    return match, case((pos > 0, func.substr(body, start, len(needle) + 110)))


def matching_documents(ids, mode):
    labels = set(ids)
    rows = select(DocumentLabel.document_id).where(DocumentLabel.label_id.in_(labels))
    if mode == "all":
        rows = rows.group_by(DocumentLabel.document_id).having(func.count() == len(labels))
    return Document.id.in_(rows)
