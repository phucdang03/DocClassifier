"""Opt-in integration test. Requires the real CMU archive and a disposable PostgreSQL database."""

import os
import time
from pathlib import Path

from sqlalchemy import func, select

from app.models import Document, DocumentAnnotation, User
from app.scripts.import_cmu_movies import (
    DEFAULT_GENRES,
    genre_counts,
    import_movies,
    load_movies,
    resolve_genres,
    select_movies,
)


def test_cmu_postgres(session_factory, storage_dir):
    assert os.getenv("TEST_POSTGRES_URL"), "Set TEST_POSTGRES_URL to a test database"
    movies = load_movies(Path(os.getenv("CMU_SOURCE", "data/MovieSummaries.tar.gz")), min_chars=200)
    genres, _ = resolve_genres(
        list(DEFAULT_GENRES), genre_counts(movies), strict=False, min_count=30
    )
    rows = select_movies(movies, genres, include_unlabeled=False, limit=5000, seed=42)
    assert len(rows) == 5000
    email = "cmu-test@example.org"
    with session_factory() as db:
        db.add(User(email=email, password_hash="unused"))
        db.commit()
    start = time.perf_counter()
    result = import_movies(session_factory, email, rows, genres)
    print(f"imported={result.imported} elapsed={time.perf_counter() - start:.2f}s")
    assert result.imported == len(rows)
    again = import_movies(session_factory, email, rows, genres)
    assert again.imported == 0 and again.skipped_existing == len(rows)
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Document)) == len(rows)
        assert db.execute(
            select(DocumentAnnotation.status, func.count()).group_by(DocumentAnnotation.status)
        ).all() == [("in_progress", len(rows))]
        assert all(
            (storage_dir / path).is_file() for path in db.scalars(select(Document.storage_path))
        )
