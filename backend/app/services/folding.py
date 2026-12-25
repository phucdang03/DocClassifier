import re
import unicodedata

VOWELS = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
SOURCE = VOWELS + VOWELS.upper() + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TARGET = "".join(unicodedata.normalize("NFD", c.lower().replace("đ", "d"))[0] for c in SOURCE)
FOLD = str.maketrans(SOURCE, TARGET)


def clean(value):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", value))
