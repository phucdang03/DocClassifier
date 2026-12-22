"""Local, read-only suggestions. Only the confirmation path changes assignments."""

import re
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer

STOP = set(
    "và là một những các có của cho với được trong này đó thì từ để về tại đã sẽ phải trên không do như theo vào đến bên ngày tháng năm chúng tôi tên số hoặc khi bằng sau cùng việc the of and a to in is for".split()
)
WORD = re.compile(r"[^\W\d_]{2,}", re.UNICODE)
LIMIT = 24000
# Match only complete opening lines, never remove individual words in the body.
NATIONAL_TITLE = re.compile(
    r"\A[\s\ufeff]*cộng\s+h(?:[oò]a|oà)\s+xã\s+hội\s+chủ\s+nghĩa\s+việt\s+nam"
    r"[ \t\r]*(?:\n|$|(?=độc\s+lập))",
    re.IGNORECASE,
)
MOTTO = re.compile(
    r"\A[\s\ufeff]*độc\s+lập[\s–—−-]+tự\s+do[\s–—−-]+hạnh\s+phúc[ \t.\r_-]*(?:\n|$)",
    re.IGNORECASE,
)


def excerpt(text, start, end):
    return text[max(0, start - 36) : end + 52].strip()


def phrases(text):
    """Prefer titles, repeated phrases and complete runs between stop words."""
    text = text[:LIMIT]
    text = MOTTO.sub("", NATIONAL_TITLE.sub("", text))
    counts = Counter()
    candidates = {}
    for line in re.finditer(r"[^\n.!?:;,]+", text):
        run = []
        for word in [*WORD.finditer(text, line.start(), line.end()), None]:
            if (
                not word
                or word.group().casefold() in STOP
                or (run and text[run[-1].end() : word.start()].strip())
            ):
                for i in range(len(run) - 1):
                    for n in range(2, min(5, len(run) - i) + 1):
                        start, end = run[i].start(), run[i + n - 1].end()
                        name = " ".join(text[start:end].split())
                        if len(name) > 100 or len(set(name.casefold().split())) < 2:
                            continue
                        key = name.casefold()
                        counts[key] += 1
                        bonus = 3 * (i == 0) + 2 * (i + n == len(run)) + 4 * (start < 80) + n / 2
                        if key not in candidates or candidates[key][0] < bonus:
                            candidates[key] = (bonus, name, start, end)
                run = []
            if word and word.group().casefold() not in STOP:
                run.append(word)
    result = []
    used = set()
    for key in sorted(candidates, key=lambda k: -(candidates[k][0] + min(counts[k], 5))):
        words = set(key.split())
        if len(words & used) >= len(words) / 2:
            continue
        _, name, start, end = candidates[key]
        result.append(dict(name=name, excerpt=excerpt(text, start, end)))
        used.update(words)
        if len(result) == 3:
            break
    return result


def rank(text, labels):
    """Cosine similarity over the document and active label descriptions."""
    if not labels:
        return []
    text = text[:LIMIT]

    def tokens(value):
        return [
            m.group().casefold() for m in WORD.finditer(value) if m.group().casefold() not in STOP
        ]

    if not tokens(text):
        return []
    corpus = [text] + [
        f"{item.name} {item.name} {(item.description or '')[:600]}" for item in labels
    ]
    matrix = TfidfVectorizer(
        tokenizer=tokens, token_pattern=None, lowercase=False, ngram_range=(1, 2), sublinear_tf=True
    ).fit_transform(corpus)
    scores = (matrix[1:] @ matrix[0].T).toarray().ravel()
    result = []
    for i in scores.argsort(kind="stable")[::-1]:
        if scores[i] <= 0 or len(result) == 3:
            break
        label = labels[i]
        terms = set(tokens(corpus[i + 1]))
        hit = next(m for m in WORD.finditer(text) if m.group().casefold() in terms)
        result.append(
            dict(
                label_id=label.id,
                name=label.name,
                score=round(float(scores[i]), 4),
                excerpt=excerpt(text, hit.start(), hit.end()),
            )
        )
    return result
