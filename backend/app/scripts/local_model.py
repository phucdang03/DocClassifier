"""Train and verify a data-only model for offline previews."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.ml.training import fit
from app.schemas.training import TrainConfig

FORMAT = "docclassifier-tfidf-logistic-v1"
LIMIT = 32 * 1024**2


def bounded_read(path, limit):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > limit:
        raise ValueError("Tệp không hợp lệ hoặc quá lớn.")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Tệp quá lớn.")
    return data


def train(path):
    rows = []
    names = {}
    for line in bounded_read(path, 4 * 1024**2).decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or row.get("split", "train") not in (
            "train",
            "validation",
            "test",
        ):
            raise ValueError
        if row.get("split", "train") != "train":
            continue
        labels = row.get("labels")
        text = row.get("text")
        if (
            not isinstance(text, str)
            or not text.strip()
            or not isinstance(labels, list)
            or not labels
        ):
            raise ValueError
        mapped = []
        for name in labels:
            if not valid_name(name):
                raise ValueError
            mapped.append(dict(name=name, label_id=names.setdefault(name, len(names) + 1)))
        rows.append(dict(text=text, labels=mapped))
    if len(names) > 100 or len(set(n.casefold() for n in names)) != len(names):
        raise ValueError
    bundle, metrics = fit(dict(train=rows, validation=[], test=[]), TrainConfig(max_features=10000))
    if metrics["unconverged_label_ids"]:
        raise ValueError
    return bundle


def valid_name(name):
    return (
        isinstance(name, str)
        and 0 < len(name) <= 100
        and name.isprintable()
        and name.strip() == name
    )


def encode(bundle):
    vec = bundle["vectorizer"]
    models = []
    for key, est in zip(bundle["label_ids"], bundle["estimators"], strict=True):
        weights = None if est == 1.0 else [*est.coef_[0].tolist(), float(est.intercept_[0])]
        models.append([bundle["names"][key], weights])
    return json.dumps(
        dict(
            format=FORMAT,
            sklearn=sklearn.__version__,
            terms=vec.get_feature_names_out().tolist(),
            idf=vec.idf_.tolist(),
            models=models,
            threshold=bundle["threshold"],
        ),
        ensure_ascii=False,
        allow_nan=False,
    ).encode()


def numbers(values, size):
    if (
        not isinstance(values, list)
        or len(values) != size
        or any(type(x) not in (float, int) for x in values)
    ):
        raise ValueError
    arr = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(arr)) or np.any(np.abs(arr) > 1e6):
        raise ValueError
    return arr


def decode(data):
    obj = json.loads(data)
    if (
        not isinstance(obj, dict)
        or obj["format"] != FORMAT
        or obj["sklearn"] != sklearn.__version__
    ):
        raise ValueError
    terms = obj["terms"]
    if (
        not isinstance(terms, list)
        or not 0 < len(terms) <= 10000
        or not all(isinstance(t, str) and t for t in terms)
        or len(set(terms)) != len(terms)
    ):
        raise ValueError
    idf = numbers(obj["idf"], len(terms))
    threshold = obj["threshold"]
    if np.any(idf < 1) or type(threshold) is not float or not 0 < threshold < 1:
        raise ValueError
    vec = TfidfVectorizer(
        vocabulary=terms, ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b", sublinear_tf=True
    )
    vec.idf_ = idf
    models = obj["models"]
    if not isinstance(models, list) or not 1 <= len(models) <= 100:
        raise ValueError
    names = {}
    estimators = []
    for i, pair in enumerate(models, 1):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError
        name, weights = pair
        if not valid_name(name) or name.casefold() in {n.casefold() for n in names.values()}:
            raise ValueError
        names[i] = name
        if weights is None:
            estimators.append(1.0)
            continue
        values = numbers(weights, len(terms) + 1)
        est = LogisticRegression()
        est.classes_ = np.array([0, 1])
        est.n_features_in_ = len(terms)
        est.coef_ = values[:-1].reshape(1, -1)
        est.intercept_ = values[-1:]
        estimators.append(est)
    return dict(
        names=names,
        label_ids=list(names),
        vectorizer=vec,
        estimators=estimators,
        threshold=threshold,
    )


def load_model(path, digest):
    data = bounded_read(path, LIMIT)
    if hashlib.sha256(data).hexdigest() != digest.lower():
        raise ValueError("SHA-256 không khớp.")
    try:
        return decode(data)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise ValueError("Mô hình JSON sai định dạng hoặc khác phiên bản scikit-learn.") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    if args.output.suffix.lower() != ".json":
        parser.error("Cần tên tệp .json mới.")
    try:
        data = encode(train(args.samples))
        if len(data) > LIMIT:
            raise ValueError
        decode(data)
        with args.output.open("xb") as out:
            out.write(data)
    except FileExistsError:
        parser.error("Tệp đích đã tồn tại.")
    except (ValueError, TypeError, OSError, RecursionError, OverflowError):
        parser.error("Kiểm tra dữ liệu huấn luyện, kích thước và đường dẫn.")
    print(hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
