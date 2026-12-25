"""Shared scoring policy for local retrieval and the held-out benchmark."""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.services.folding import FOLD


def lexical(passages):
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b\w+\b"
    )
    try:
        index = vectorizer.fit_transform([s.translate(FOLD) for s in passages])
    except ValueError:
        return lambda query: np.zeros(len(passages))

    def score(query):
        return (index @ vectorizer.transform([query.translate(FOLD)]).T).toarray().ravel()

    return score


def hybrid(words, semantic):
    # E5 cosine scores are compressed near one. Put them on a comparable scale.
    return 0.25 * words + 0.75 * np.clip((semantic - 0.70) / 0.30, 0, 1)
