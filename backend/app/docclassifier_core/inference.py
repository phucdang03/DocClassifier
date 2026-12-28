"""Inference on an already loaded, trusted TF-IDF model bundle."""

import numpy as np
from sklearn.linear_model import LogisticRegression


class InvalidProbability(ValueError):
    pass


def feature_probabilities(bundle, features):
    return np.column_stack(
        [
            model.predict_proba(features)[:, 1]
            if isinstance(model, LogisticRegression)
            else np.full(features.shape[0], model)
            for model in bundle["estimators"]
        ]
    )


def classify_text(bundle, text: str) -> dict:
    if not text.strip():
        raise ValueError("Empty text")
    features = bundle["vectorizer"].transform([text])
    if not features.nnz:
        return dict(no_features=True, scores=[])
    values = feature_probabilities(bundle, features)[0]
    if not np.all((values >= 0) & (values <= 1)):
        raise InvalidProbability("Invalid model probability")
    threshold = bundle["threshold"]
    scores = [
        dict(
            label_id=key,
            name=bundle["names"][key],
            probability=float(value),
            threshold=threshold,
            selected=bool(value >= threshold),
        )
        for key, value in zip(bundle["label_ids"], values, strict=True)
    ]
    scores.sort(key=lambda score: (-score["probability"], score["label_id"]))
    return dict(no_features=False, scores=scores)
