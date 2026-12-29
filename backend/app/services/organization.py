"""Bounded, read-only suggestions within a single account."""

from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy import func, select

from app.models import AnnotationEvent, Document, DocumentContent, DocumentLabel, Label, Prediction
from app.services.agent import scope
from app.services.discovery import STOP
from app.services.folding import FOLD, clean
from app.services.taxonomy import require_set

LIMIT = 80
PREFIX = 6000


def clusters(rows):
    texts = [clean(row.text).strip().casefold() for row in rows]
    if len(rows) < 2:
        return [], []
    try:
        matrix = TfidfVectorizer(
            stop_words=sorted(STOP), ngram_range=(1, 2), sublinear_tf=True
        ).fit_transform(texts)
        scores = (matrix @ matrix.T).toarray()
    except ValueError:
        scores = None
    pairs = []
    neighbors = {i: [] for i in range(len(rows))}
    for i, j in combinations(range(len(rows)), 2):
        if not texts[i] or not texts[j]:
            continue
        exact = texts[i] == texts[j] and max(rows[i].size, rows[j].size) <= PREFIX
        score = 1.0 if exact else float(scores[i, j]) if scores is not None else 0
        if score >= 0.82:
            pairs.append(dict(ids=[rows[i].id, rows[j].id], exact=exact, score=round(score, 3)))
        if score >= 0.32:
            neighbors[i].append((score, j))
            neighbors[j].append((score, i))
    groups = []
    used = set()
    for i in sorted(neighbors, key=lambda k: -len(neighbors[k])):
        if i in used:
            continue
        others = [j for _, j in sorted(neighbors[i], reverse=True) if j not in used][:9]
        if others:
            members = [i, *others]
            used.update(members)
            groups.append([rows[j].id for j in members])
    pairs.sort(key=lambda p: (p["exact"], p["score"]), reverse=True)
    return groups, pairs[:20]


def similar_labels(labels, encoder):
    names = [clean(label.name).strip().translate(FOLD) for label in labels]
    scores = None
    if encoder is not None and len(labels) > 1:
        queries = ["query: " + label.name for label in labels]
        try:
            vectors = np.vstack([encoder(queries[i : i + 8]) for i in range(0, len(labels), 8)])
            matrix = vectors @ vectors.T
            if matrix.shape == (len(labels), len(labels)) and np.isfinite(matrix).all():
                scores = matrix
        except Exception:
            # Keep name comparison available if the optional local encoder fails.
            pass
    suggestions = []
    for i, j in combinations(range(len(names)), 2):
        a, b = names[i], names[j]
        if a == b or (
            min(len(a), len(b)) >= 5
            and (set(a.split()) == set(b.split()) or SequenceMatcher(None, a, b).ratio() >= 0.86)
        ):
            reason = "Tên gần giống"
        elif scores is not None and scores[i, j] >= 0.94:
            reason = "Ngữ nghĩa E5"
        else:
            continue
        suggestions.append([labels[i].name, labels[j].name, reason])
        if len(suggestions) == 10:
            break
    return suggestions, scores is not None


def quality(db, user, sid):
    e = AnnotationEvent
    events = db.execute(
        select(e.labels, Prediction.scores, Prediction.no_features)
        .join(Prediction, Prediction.id == e.prediction_id)
        .join(Document, Document.id == e.document_id)
        .where(
            Document.owner_id == user.id,
            Document.trashed_at.is_(None),
            e.actor_id == user.id,
            e.label_set_id == sid,
            Prediction.document_id == e.document_id,
            Prediction.label_set_id == sid,
            e.action.in_(["feedback_saved", "submitted"]),
        )
        .order_by(e.occurred_at.desc(), e.document_id.desc(), e.revision.desc())
        .limit(100)
    ).all()
    changes = Counter()
    corrected = 0
    for labels, scores, empty in events:
        actual = {x["label_id"] for x in labels}
        predicted = {x["label_id"] for x in scores if x["selected"]}
        corrected += int(empty or actual != predicted)
        for row in scores:
            if row["label_id"] in predicted - actual:
                changes[(row["name"], "removed")] += 1
        for row in labels:
            if row["label_id"] in actual - predicted:
                changes[(row["name"], "added")] += 1
    return dict(
        total=len(events),
        corrected=corrected,
        changes=[
            dict(name=name, kind=kind, count=count)
            for (name, kind), count in changes.most_common(10)
        ],
    )


def overview(db, user, sid, encoder=None):
    require_set(db, sid, user)
    rows = db.execute(
        select(
            Document.id,
            Document.filename,
            Document.folder,
            func.substr(DocumentContent.text, 1, PREFIX).label("text"),
            func.length(DocumentContent.text).label("size"),
        )
        .join(DocumentContent)
        .where(*scope(user))
        .order_by(Document.created_at.desc(), Document.id.desc())
        .limit(LIMIT + 1)
    ).all()
    groups, pairs = clusters(rows[:LIMIT])
    labels = db.execute(
        select(Label.id, Label.name)
        .where(Label.label_set_id == sid, Label.is_active)
        .order_by(Label.id)
        .limit(101)
    ).all()
    counts = (
        db.execute(
            select(Label.id, Label.name, func.count(Document.id).label("total"))
            .join(DocumentLabel, DocumentLabel.label_id == Label.id)
            .join(Document, Document.id == DocumentLabel.document_id)
            .where(
                Document.owner_id == user.id,
                Document.trashed_at.is_(None),
                Label.label_set_id == sid,
                Label.is_active,
            )
            .group_by(Label.id, Label.name)
            .order_by(func.count(Document.id).desc(), Label.id)
            .limit(30)
        )
        .mappings()
        .all()
    )
    similar, semantic = similar_labels(labels[:100], encoder)
    return dict(
        documents=[dict(id=r.id, filename=r.filename, folder=r.folder) for r in rows[:LIMIT]],
        more=len(rows) > LIMIT,
        groups=groups,
        pairs=pairs,
        folders=[dict(x) for x in counts],
        similar=similar,
        semantic=semantic,
        more_labels=len(labels) > 100,
        quality=quality(db, user, sid),
    )
