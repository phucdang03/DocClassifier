"""Read-only ranking. Personal examples live only for one request."""

import re
from collections import defaultdict

import numpy as np
from fastapi import HTTPException
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy import func, select

from app.models import Document, DocumentContent, DocumentLabel, Label
from app.services import discovery, predictions

PROFILES = {
    "công nghệ": "công nghệ thông tin, phần mềm, phần cứng, lập trình, dữ liệu, máy tính, mạng, hệ thống, bảo mật",
    "nhân sự": "nhân lực, tuyển dụng, nhân viên, lao động, tiền lương, đào tạo nhân viên, phúc lợi, chấm công, việc làm",
    "pháp lý": "pháp luật, luật pháp, quy định, quyền và nghĩa vụ, hợp đồng, tố tụng, tranh chấp, tòa án",
    "tài chính": "kế toán, thuế, tiền tệ, ngân hàng, ngân sách, thanh toán, hóa đơn, doanh thu, chi phí, đầu tư",
    "giáo dục": "dạy học, học tập, đào tạo, trường học, giáo viên, sinh viên, thi cử, học bổng, giảng dạy",
}


# Conservative lexical fallback. Do not repurpose custom descriptions or alter E5 prompts.
SIGNALS = {
    "tài chính": "kế toán|tiền tệ|ngân hàng|ngân sách|thanh toán|hóa đơn|doanh thu|chi phí|đầu tư|công nợ|số dư|dự toán|hạch toán|dòng tiền|tiền mặt|quỹ thưởng|bảng lương|thu nhập|lợi nhuận|chuyển tiền|khoản vay|tiền thưởng",
    "nhân sự": "nhân lực|tuyển dụng|nhân viên|lao động|tiền lương|phúc lợi|chấm công|việc làm|ứng viên|thử việc|nghỉ phép|thăng chức|phỏng vấn|nghỉ việc|bảng lương|phụ cấp",
    "pháp lý": "pháp luật|luật pháp|quy định|hợp đồng|tố tụng|tranh chấp|tòa án|điều khoản|bồi thường|khởi kiện|vi phạm|thẩm quyền|quyền riêng tư|sở hữu trí tuệ|ủy quyền|bản quyền|thỏa thuận",
    "công nghệ": "phần mềm|phần cứng|lập trình|dữ liệu|máy tính|bảo mật|máy chủ|điện toán|mạng nội bộ|mã nguồn|sao lưu|ứng dụng|thiết bị mạng|máy trạm",
    "giáo dục": "dạy học|học tập|trường học|giáo viên|sinh viên|thi cử|học bổng|giảng dạy",
}


def compile_signal(terms):
    alternatives = "|".join(re.escape(t).replace(r"\ ", r"\s{1,4}") for t in terms.split("|"))
    return re.compile(r"(?<!\w)(?:" + alternatives + r")(?!\w)", re.IGNORECASE)


SIGNAL_PATTERNS = {key: compile_signal(value) for key, value in SIGNALS.items()}


# Explicit topic exclusions only. "Không được", "chưa" and "không chỉ" can
# express obligations, pending actions and inclusion respectively.
EXCLUSION = re.compile(
    r"(?<!\w)không\s+(?:đề cập(?:\s+đến)?|bao gồm|liên quan(?:\s+đến)?|"
    r"bàn về|xét đến|phải (?:là )?tài liệu về)(?!\w)"
    r"(?:(?!\b(?:nhưng|tuy nhiên|thay vào đó|mà là)\b)[^.!?;\n]){0,240}",
    re.I,
)


def contextual_text(text):
    # Replace excluded text with punctuation, not spaces that could join phrases.
    return EXCLUSION.sub(lambda m: "·" * len(m.group()), text)


def final_topic(text, pattern):
    """A lost paragraph break needs stronger evidence than an intact line."""
    tail = text.rstrip()
    if not tail.endswith((".", "!", "?")):
        return None
    boundary = max(tail.rfind(mark, 0, len(tail) - 1) for mark in ".!?")
    start = boundary + 1
    if start < 180 or not 50 <= len(tail) - start <= 240:
        return None
    return nearby_terms(tail, pattern, start, 3)


def nearby_terms(text, pattern, start, minimum):
    hits = {}
    for match in pattern.finditer(text, start):
        key = " ".join(match.group().casefold().split())
        hits[key] = match.start()
        hits = {k: v for k, v in hits.items() if match.start() - v <= 160}
        if len(hits) >= minimum:
            return min(hits.values()), match.end()
    return None


def topic_signals(text, labels):
    for label in labels:
        pattern = SIGNAL_PATTERNS.get(label.name.casefold())
        if not pattern or label.description:
            continue
        hits = {}
        for match in pattern.finditer(text):
            key = " ".join(match.group().casefold().split())
            hits.setdefault(key, match)
            if len(hits) == 3:
                break
        if hits:
            first = next(iter(hits.values()))
            # Avoid incidental one-off mentions deep in a long document.
            if first.start() >= 180 and len(hits) < 2:
                continue
            yield label.id, len(hits), first.group(), discovery.excerpt(text, *first.span())


def recent(db, owner, sid, current):
    eligible = (
        select(DocumentLabel.document_id, DocumentLabel.label_id, DocumentLabel.labeled_at)
        .join(Document, Document.id == DocumentLabel.document_id)
        .join(Label, Label.id == DocumentLabel.label_id)
        .where(
            Document.owner_id == owner,
            Document.trashed_at.is_(None),
            Document.status == "extracted",
            Document.id != current,
            Label.label_set_id == sid,
            Label.is_active,
            DocumentLabel.labeled_by == owner,
            DocumentLabel.source == "manual",
        )
        .cte()
    )
    ids = (
        select(eligible.c.document_id)
        .group_by(eligible.c.document_id)
        .order_by(func.max(eligible.c.labeled_at).desc(), eligible.c.document_id.desc())
        .limit(40)
    )
    assignments = defaultdict(list)
    for doc, label in db.execute(
        select(eligible.c.document_id, eligible.c.label_id).where(eligible.c.document_id.in_(ids))
    ):
        assignments[doc].append(label)
    if not assignments:
        return []
    rows = db.execute(
        select(DocumentContent.document_id, func.substr(DocumentContent.text, 1, 4000))
        .join(Document, Document.id == DocumentContent.document_id)
        .where(
            Document.id.in_(assignments.keys()),
            Document.owner_id == owner,
            Document.trashed_at.is_(None),
            Document.status == "extracted",
        )
        .order_by(Document.id.desc())
    )
    return [(text, assignments[doc]) for doc, text in rows if text]


def neighbors(text, examples):
    if not examples or not discovery.WORD.search(text[:4000]):
        return {}
    matrix = TfidfVectorizer(
        ngram_range=(1, 2), sublinear_tf=True, stop_words=sorted(discovery.STOP)
    )
    try:
        vectors = matrix.fit_transform([text[:4000], *(t[:4000] for t, _ in examples)])
    except ValueError:  # Empty vocabulary after filtering.
        return {}
    scores = (vectors[1:] @ vectors[0].T).toarray().ravel()
    hits = defaultdict(list)
    for i in np.argsort(-scores, kind="stable")[:3]:
        if scores[i] >= 0.28:
            for label in examples[i][1]:
                hits[label].append(float(scores[i]))
    return hits


def semantic(text, labels, encoder):
    queries = []
    for label in labels:
        description = (label.description or PROFILES.get(label.name.casefold(), ""))[:600]
        queries.append("query: " + " - ".join(filter(None, [label.name, description])))
    passages = ["passage: " + text[i : i + 900] for i in range(0, min(3600, len(text)), 900)]
    docs = encoder(passages)
    vectors = np.vstack([encoder(queries[i : i + 8]) for i in range(0, len(labels), 8)])
    scores = (docs @ vectors.T).max(axis=0)
    if scores.shape != (len(labels),) or not np.isfinite(scores).all():
        raise ValueError("Invalid embeddings")
    cutoff = max(0.84, max(scores) - 0.012)
    return {labels[i].id: float(scores[i]) for i in np.argsort(-scores)[:3] if scores[i] >= cutoff}


def confidence(items):
    """Ordinal evidence levels, not calibrated probabilities."""
    kinds = {item["source"] for item in items}
    if len(kinds) >= 2:
        return "high"
    item = items[0]
    if (
        "keyword" in kinds
        or "model" in kinds
        or ("phrase" in kinds and item["score"] >= 2)
        or ("history" in kinds and item["count"] >= 2)
        or ("semantic" in kinds and item["score"] >= 0.85)
    ):
        return "medium"
    return "low"


def section_signal(text, pattern):
    """Recover a coherent secondary topic, never a single incidental mention."""
    offset = 0
    for line in text.splitlines(keepends=True):
        start = offset
        offset += len(line)
        if start < 180:
            continue
        if span := nearby_terms(line, pattern, 0, 2):
            return start + span[0], start + span[1]
    return None


def select_candidates(order, evidence, opening, sections):
    """Suppress incidental secondary mentions in long texts, preserving direct evidence."""
    selected = []
    for lid in order:
        items = evidence[lid]
        kinds = {e["source"] for e in items}
        if opening is not None and len(kinds) == 1:
            item = items[0]
            if "keyword" in kinds and lid not in opening and item["score"] < 0.08:
                continue
            if (
                selected
                and lid not in sections
                and not (
                    "model" in kinds
                    or lid in opening
                    or ("history" in kinds and item["count"] >= 2)
                )
            ):
                continue
        selected.append(lid)
        if len(selected) == 3:
            break
    return selected


def suggest(
    db,
    group,
    text,
    labels,
    encoder,
    examples=None,
    *,
    use_phrases=True,
    use_precision=True,
    use_recall=True,
    use_context=True,
):
    active = {item.id: item.name for item in labels}
    evidence = defaultdict(list)
    weight = defaultdict(float)
    sources = ["keyword"]
    unavailable = []

    def add(label, source, score, points, **details):
        if label in active:
            evidence[label].append(dict(source=source, score=round(score, 4), **details))
            weight[label] += points

    # A single common word in a multi-word name can swamp stronger signals.
    original = text[: discovery.LIMIT]
    contextual = use_context and use_precision and use_recall and use_phrases
    prefix = contextual_text(original) if contextual else original
    lexical = discovery.rank(prefix, labels)
    excluded_only = set()
    if prefix != original:
        for label in labels:
            name = label.name.casefold()
            if label.description or name not in SIGNAL_PATTERNS:
                continue
            mentions = compile_signal(name + "|" + SIGNALS[name])
            if mentions.search(original) and not mentions.search(prefix):
                excluded_only.add(label.id)
    opening = set() if use_precision and len(prefix) >= 300 else None
    for hit in lexical:
        phrase = r"\s+".join(map(re.escape, hit["name"].split()))
        match = re.search(r"(?<!\w)" + phrase + r"(?!\w)", prefix, re.IGNORECASE)
        if match:
            if opening is not None and match.start() < 180:
                opening.add(hit["label_id"])
            add(
                hit["label_id"],
                "keyword",
                hit["score"],
                1 + hit["score"],
                excerpt=discovery.excerpt(original, match.start(), match.end()),
            )
    if examples is not None:
        sources.append("history")
        for label, scores in neighbors(text, examples).items():
            add(label, "history", scores[0], 2 + scores[0], count=len(scores))
    if text.strip() and labels:
        if group.owner_id is None:
            try:
                result = predictions.classify(db, group.id, text)
            except HTTPException as exc:
                if exc.status_code not in (404, 409):
                    raise
                unavailable.append("model" if exc.status_code == 404 else "incompatible")
            else:
                sources.append("model")
                for item in result.scores:
                    if item.selected and not result.no_features:
                        add(
                            item.label_id,
                            "model",
                            item.probability,
                            2 + item.probability,
                            threshold=item.threshold,
                        )
        if encoder is None or len(labels) > 64:
            unavailable.append("semantic" if encoder is None else "limit")
        else:
            try:
                matches = semantic(text, labels, encoder)
            except Exception:  # Isolate optional ONNX runtime failures from manual labeling.
                unavailable.append("encoder_error")
            else:
                sources.append("semantic")
                for label, score in matches.items():
                    if label not in excluded_only:
                        add(label, "semantic", score, 1 + score)
    # Only coherent late sections may supply an additional vote alongside E5.
    sections = set()
    if use_phrases and "model" not in sources and (use_precision or "semantic" not in sources):
        signals = list(topic_signals(prefix, labels))
        recovered = {}
        if contextual and opening is not None:
            for lid, count, _, _ in signals:
                if count >= 3 and (
                    span := final_topic(prefix, SIGNAL_PATTERNS[active[lid].casefold()])
                ):
                    recovered[lid] = span
        for lid, count, phrase, excerpt in signals:
            section = None
            if use_recall and opening is not None and count >= 2:
                section = section_signal(prefix, SIGNAL_PATTERNS[active[lid].casefold()])
            if not section:
                section = recovered.get(lid)
            if section:
                sections.add(lid)
            # Keep an independently supported opening topic when the last
            # sentence would otherwise be the only suggestion alongside E5.
            strong_start = (
                bool(recovered)
                and len(
                    {
                        " ".join(m.group().casefold().split())
                        for m in SIGNAL_PATTERNS[active[lid].casefold()].finditer(prefix[:180])
                    }
                )
                >= 3
            )
            if (
                "semantic" in sources
                and lid not in sections
                and not strong_start
                and not any(e["source"] == "semantic" for e in evidence.get(lid, ()))
            ):
                continue
            if opening is not None and prefix.find(phrase) < 180:
                opening.add(lid)
            if "phrase" not in sources:
                sources.append("phrase")
            start = prefix.find(phrase)
            end = start + len(phrase)
            if section and lid not in opening:
                start, end = section
                phrase = SIGNAL_PATTERNS[active[lid].casefold()].match(prefix, start).group()
            excerpt = discovery.excerpt(original, start, end)
            add(lid, "phrase", count, 0.6 + 0.1 * count, phrase=phrase, excerpt=excerpt)
    if not use_precision and not weight and lexical:
        hit = lexical[0]
        add(
            hit["label_id"],
            "keyword",
            hit["score"],
            hit["score"],
            partial=True,
            excerpt=hit["excerpt"],
        )
    # A passing reference later in a long text should not displace its opening topic.
    for lid in opening or ():
        weight[lid] += 0.3
    order = sorted(weight, key=lambda lid: (-weight[lid], lid))
    # Preserve a leading single signal (often the subject) and suppress only
    # weak trailing mentions after three distinct terms from the main topic.
    dominant = min(
        (
            prefix.find(e["phrase"])
            for lid in order
            for e in evidence[lid]
            if e["source"] == "phrase" and e["score"] >= 3
        ),
        default=None,
    )
    if contextual and dominant is not None:
        order = [
            lid
            for lid in order
            if not (
                len(evidence[lid]) == 1
                and evidence[lid][0]["source"] == "phrase"
                and evidence[lid][0]["score"] == 1
                and prefix.find(evidence[lid][0]["phrase"]) > dominant
            )
        ]
    if use_precision:
        order = select_candidates(order, evidence, opening, sections)
    else:
        order = order[:3]
    reason = None
    if not order:
        reason = "weak" if weight or lexical else "none"
    return dict(
        sources=sources,
        unavailable=unavailable,
        examples=len(examples or []),
        abstention=reason,
        matches=[
            dict(
                label_id=i, name=active[i], evidence=evidence[i], confidence=confidence(evidence[i])
            )
            for i in order
        ],
    )
