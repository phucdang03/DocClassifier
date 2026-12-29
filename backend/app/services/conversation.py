"""Local, read-only dialogue. Only user messages determine intent."""

import re
from hashlib import sha256

import numpy as np
from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import select

from app.models import Document, DocumentLabel, Label
from app.services import adaptive, agent, answers, semantic
from app.services.documents import clean_filename
from app.services.folding import FOLD, clean
from app.services.taxonomy import require_set

LIMIT = 24000


class Source(agent.Strict):
    id: agent.Id
    revision: str = Field(pattern="^[a-f0-9]{64}$")


class Turn(agent.Strict):
    message: str = Field(min_length=2, max_length=255, pattern=r"^[^\x00-\x1f]+$")
    label_set_id: agent.Id
    sources: list[Source] = Field(default_factory=list, max_length=4)


def sentences(row):
    # Preserve offsets for the existing source viewer. Never cross a known page boundary.
    seen = {}
    for start, end, _ in semantic.spans(row.text[:LIMIT], row.meta.get("page_starts", [])):
        for match in re.finditer(r"\S[^\n]*?(?:[.!?;](?=\s|$)|(?=\n|$))", row.text[start:end]):
            text = match.group().rstrip()
            if not text:
                continue
            left = start + match.start()
            seen.setdefault(clean(text).casefold(), (left, left + len(text)))
    return seen


def extracts(rows, compare, focus, original=None):
    sections = [sentences(row) for row in rows]
    if focus:
        sections = [
            {k: v for k, v in parts.items() if answers.supports(focus, k, original=original)}
            for parts in sections
        ]
    common = set.intersection(*(set(s) for s in sections)) if compare else set()
    result = []
    for row, parts in zip(rows, sections, strict=True):
        if compare:
            chosen = [k for k in parts if k in common][:1] + [k for k in parts if k not in common][
                :2
            ]
        else:
            # Lead sentence plus passages with distinct vocabulary.
            chosen = []
            used = set()
            for key in parts:
                terms = answers.terms(key)
                if not chosen or len(terms - used) >= 2 or any(c.isdigit() for c in key):
                    chosen.append(key)
                    used.update(terms)
                if len(chosen) == 3:
                    break
        result.append(
            [dict(**answers.cite(row, *parts[key]), shared=key in common) for key in chosen]
        )
    return result


def literal_terms(message):
    # Keep numbers, negation and subject terms. Remove conversational framing only.
    value = message.translate(FOLD).casefold().strip(" .!?")
    value = re.sub(
        r"^(?:ban co the |vui long |lam on |hay |giup toi |cho toi biet |cho minh hoi |con )+",
        "",
        value,
    )
    value = re.sub(r" (?:thi sao|duoc khong|giup toi|nhe|voi a)$", "", value)
    return value or message


def question_terms(message):
    value = literal_terms(message)
    for pattern, replacement in [
        (r"\b(?:khoan tien|khoan|tien) dat coc\b", "tien coc"),
        (r"\bdat coc\b", "coc"),
        (r"\b(?:ngay )?(?:dao han|ket thuc hieu luc)\b", "het han"),
        (r"\b(?:muc phi hoc tap|chi phi hoc tap)\b", "hoc phi"),
        (r"\b(?:bao nhieu tien|may dong)\b", "bao nhieu"),
    ]:
        value = re.sub(pattern, replacement, value)
    return value or message


def query_encoder(encoder, message):
    """Encode the original accented question once, even for four scoped searches."""
    if encoder is None:
        return None
    try:
        vector = encoder(["query: " + message])
        if vector.shape != (1, 384) or not np.isfinite(vector).all():
            return None
    except Exception:
        # A failed optional local model must not disable keyword retrieval.
        return None
    return lambda _batch: vector


def respond(db, user, turn, encoder):
    group = require_set(db, turn.label_set_id, user)
    message = clean(turn.message).strip()
    command = message.translate(FOLD).casefold().rstrip("?.!")
    lookup = command.startswith("tim ")
    more = False
    refs = []
    if lookup:
        query = message[4:].strip().rstrip("?.!")
        if not 1 <= len(query) <= 100:
            raise HTTPException(422, "Nhập cụm tìm từ 1 đến 100 ký tự.")
        hits = agent.find(db, user, agent.Search(query=query))["matches"]
        more = len(hits) > 4
        ids = [hit["id"] for hit in hits[:4]]
        intent = "search"
    else:
        ids = [s.id for s in turn.sources]
        if len(set(ids)) != len(ids):
            raise HTTPException(422, "Tài liệu bị lặp.")
        if command.startswith("tom tat"):
            intent = "summary"
        elif command.startswith("so sanh"):
            intent = "compare"
        elif command.startswith("phan loai"):
            intent = "classify"
        elif command in {"goi y quy tac", "de xuat quy tac", "sap xep"}:
            intent = "rules"
        elif command.startswith("gan nhan "):
            intent = "label"
        else:
            intent = "answer"
        if intent == "answer":
            encoder = query_encoder(encoder, message)
        if not ids:
            if intent != "answer":
                raise HTTPException(422, "Hãy tìm và chọn tài liệu trước.")
            refs = answers.retrieve(
                db, user.id, question_terms(message), None, encoder, original=literal_terms(message)
            )
            ids = [r["document_id"] for r in refs]
    if intent == "compare" and len(ids) < 2:
        raise HTTPException(422, "Chọn ít nhất hai tài liệu để so sánh.")
    rows = []
    items = []
    versions = {s.id: s.revision for s in turn.sources} if not lookup else {}
    for i in ids:
        row = db.execute(answers.documents(user.id, i)).first()
        if not row:
            raise HTTPException(404, "Tài liệu không còn khả dụng. Hãy tìm lại.")
        revision = sha256(row.text.encode()).hexdigest()
        if i in versions and versions[i] != revision:
            raise HTTPException(409, "Nội dung đã đổi. Hãy tìm lại.")
        rows.append(row)
        items.append(
            dict(
                id=i,
                filename=row.filename,
                revision=revision,
                citations=[],
                labels=[],
                truncated=False,
            )
        )
    actions = []
    if intent in {"summary", "compare"} and rows:
        focus = (
            message.split(maxsplit=2)[2].strip(" .?!:")
            if len(message.split(maxsplit=2)) > 2
            else ""
        )
        if not answers.terms(focus) or focus.translate(FOLD).casefold() in {
            "cac tep",
            "cac tep nay",
            "hai tai lieu",
            "2 tai lieu",
        }:
            focus = ""
        for item, row, citations in zip(
            items,
            rows,
            extracts(rows, intent == "compare", question_terms(focus), literal_terms(focus)),
            strict=True,
        ):
            item.update(citations=citations, truncated=len(row.text) > LIMIT)
    if intent == "answer":
        question = question_terms(message)
        for item in items:
            citations = (
                [r for r in refs if r["document_id"] == item["id"]]
                if refs
                else answers.retrieve(
                    db, user.id, question, item["id"], encoder, original=literal_terms(message)
                )
            )
            if any(r["text_revision"] != item["revision"] for r in citations):
                raise HTTPException(409, "Nguồn đã thay đổi. Hãy tìm lại.")
            item["citations"] = citations
    if intent in {"classify", "rules", "label"}:
        actions = proposals(db, user, group, intent, message, ids, items, rows, encoder)
    return dict(intent=intent, items=items, more=more, actions=actions)


def proposals(db, user, group, intent, message, ids, items, rows, encoder):
    labels = db.scalars(
        select(Label)
        .where(Label.label_set_id == group.id, Label.is_active)
        .order_by(Label.id)
        .limit(501)
    ).all()
    if len(labels) > 500:
        raise HTTPException(422, "Chọn bộ có tối đa 500 nhãn.")
    by_id = {label.id: label.name for label in labels}
    existing = set(
        db.execute(
            select(DocumentLabel.document_id, DocumentLabel.label_id).where(
                DocumentLabel.document_id.in_(ids), DocumentLabel.label_id.in_(list(by_id))
            )
        )
    )
    targets = {}
    if intent == "label":
        name = message[len("Gán nhãn ") :].strip().casefold()
        target = next((label.id for label in labels if clean(label.name).casefold() == name), None)
        if target is None:
            raise HTTPException(422, "Hãy nhập đúng tên nhãn đang hoạt động trong bộ này.")
        targets[target] = [i for i in ids if (i, target) not in existing]
    elif intent == "rules":
        folders = {
            i: folder
            for i, folder in db.execute(
                select(Document.id, Document.folder).where(Document.id.in_(ids), *agent.scope(user))
            )
        }
        targets = {
            lid: [i for i in ids if (i, lid) in existing and i in folders and folders[i] != name]
            for lid, name in by_id.items()
            if name not in {".", ".."} and clean_filename(name) == name
        }
    else:
        for item, row in zip(items, rows, strict=True):
            result = adaptive.suggest(db, group, row.text, labels, encoder)
            item["labels"] = result["matches"]
            item["abstention"] = result["abstention"]
            for match in result["matches"]:
                lid = match["label_id"]
                if (row.id, lid) not in existing:
                    targets.setdefault(lid, []).append(row.id)
    actions = [
        dict(
            kind="folder" if intent == "rules" else "label",
            label_id=lid,
            name=by_id[lid],
            ids=chosen,
        )
        for lid, chosen in targets.items()
        if chosen
    ][:12]
    return actions
