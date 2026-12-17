import warnings

import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support

from app.schemas.training import TrainConfig


def probabilities(bundle, texts):
    return feature_probabilities(bundle, bundle["vectorizer"].transform(texts))


def feature_probabilities(bundle, features):
    return np.column_stack(
        [
            model.predict_proba(features)[:, 1]
            if isinstance(model, LogisticRegression)
            else np.full(features.shape[0], model)
            for model in bundle["estimators"]
        ]
    )


def evaluate(bundle, rows):
    if not rows:
        return None
    predictions = probabilities(bundle, [r["text"] for r in rows]) >= bundle["threshold"]
    targets = [{label["label_id"] for label in r["labels"]} for r in rows]
    ids = bundle["label_ids"]
    unseen = sorted(set().union(*targets).difference(ids))
    # Count labels missing from train as misses, without adding outputs to the model.
    predictions = np.pad(predictions, ((0, 0), (0, len(unseen))))
    scores = []
    for i, label_id in enumerate(ids + unseen):
        truth = np.array([label_id in t for t in targets])
        p, r, f, s = precision_recall_fscore_support(
            truth, predictions[:, i], labels=[True], average=None, zero_division=0
        )
        scores.append(
            dict(
                label_id=label_id,
                precision=float(p[0]),
                recall=float(r[0]),
                f1=float(f[0]),
                support=int(s[0]),
            )
        )
    truth = np.array([[key in t for key in ids + unseen] for t in targets])
    p, r, f, _ = precision_recall_fscore_support(
        truth.ravel(), predictions.ravel(), average="binary", zero_division=0
    )
    return dict(
        samples=len(rows),
        precision_micro=float(p),
        recall_micro=float(r),
        f1_micro=float(f),
        f1_macro=float(np.mean([s["f1"] for s in scores])),
        exact_match=float(np.mean((truth == predictions).all(axis=1))),
        unseen_label_ids=unseen,
        per_label=scores,
    )


def fit(splits, config: TrainConfig):
    train = splits["train"]
    names = {label["label_id"]: label["name"] for row in train for label in row["labels"]}
    ids = sorted(names)
    targets = [{label["label_id"] for label in r["labels"]} for r in train]
    if len(train) < 2 or len(set(map(frozenset, targets))) < 2:
        raise ValueError("Train cần ít nhất hai mẫu có tập nhãn khác nhau")
    vectorizer = TfidfVectorizer(
        max_features=config.max_features,
        ngram_range=(1, config.ngram_max),
        token_pattern=r"(?u)\b\w+\b",
        sublinear_tf=True,
    )
    try:
        features = vectorizer.fit_transform(row["text"] for row in train)
    except ValueError as exc:
        raise ValueError("Không có từ hợp lệ trong train") from exc
    models = []
    constants = []
    unconverged = []
    for key in ids:
        y = np.array([int(key in target) for target in targets])
        if y.all():
            models.append(1.0)
            constants.append(key)
            continue
        classifier = LogisticRegression(
            C=config.c,
            class_weight="balanced" if config.balanced else None,
            max_iter=500,
            solver="liblinear",
            random_state=42,
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            classifier.fit(features, y)
        if any(issubclass(w.category, ConvergenceWarning) for w in caught):
            unconverged.append(key)
        models.append(classifier)
    bundle = dict(
        vectorizer=vectorizer,
        estimators=models,
        label_ids=ids,
        names=names,
        threshold=config.threshold,
        sklearn_version=sklearn.__version__,
    )
    metrics = dict(
        train_samples=len(train),
        features=features.shape[1],
        constant_label_ids=constants,
        unconverged_label_ids=unconverged,
        validation=evaluate(bundle, splits["validation"]),
        test=evaluate(bundle, splits["test"]),
    )
    return bundle, metrics
