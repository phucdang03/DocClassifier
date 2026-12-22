import os
from contextlib import contextmanager
from uuid import uuid4

# Phải đặt trước khi import app (settings đọc biến môi trường lúc import).
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret-key-test-secret-key-0123")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine, event, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import make_url
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import settings
from app.core.database import Base, get_db, get_session_factory
from app.main import app
from app.models.user import User


@compiles(BigInteger, "sqlite")
def _bigint_as_integer_on_sqlite(type_, compiler, **kw):
    # SQLite chỉ tự tăng khóa chính với kiểu INTEGER
    return "INTEGER"


@compiles(JSONB, "sqlite")
def _jsonb_as_json_on_sqlite(type_, compiler, **kw):
    return "JSON"


@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    """Mỗi test lưu file upload vào thư mục tạm riêng."""
    path = tmp_path / "storage"
    monkeypatch.setattr(settings, "storage_dir", path)
    return path


@pytest.fixture()
def session_factory():
    if url := os.getenv("TEST_POSTGRES_URL"):
        with postgres_schema(url) as pg:
            Base.metadata.create_all(pg)
            yield sessionmaker(bind=pg, autoflush=False, expire_on_commit=False)
        return

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")  # để ON DELETE CASCADE hoạt động

    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture()
def client(session_factory, monkeypatch):
    monkeypatch.setattr(settings, "inline_extraction", True)

    def override_get_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(client, session_factory):
    """Tạo user qua API, tùy chọn nâng role, trả về header Authorization."""

    def _make(email="user@example.com", password="password123", role="user"):
        client.post("/api/auth/register", json={"email": email, "password": password})
        if role != "user":
            with session_factory() as db:
                user = db.scalar(select(User).where(User.email == email))
                user.role = role
                db.commit()
        resp = client.post("/api/auth/login", data={"username": email, "password": password})
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    return _make


@contextmanager
def postgres_schema(url):
    # Ép search_path vào schema ngẫu nhiên, không đưa public vào phạm vi tìm kiếm.
    parsed = make_url(url)
    if parsed.drivername != "postgresql+psycopg":
        raise ValueError("TEST_POSTGRES_URL requires postgresql+psycopg")
    name = "doc_test_" + uuid4().hex
    root = create_engine(parsed)
    scoped = create_engine(parsed.update_query_dict({"options": f"-csearch_path={name}"}))
    try:
        with root.begin() as conn:
            conn.execute(CreateSchema(name))
        try:
            with scoped.connect() as conn:
                if conn.exec_driver_sql("SELECT current_schema()").scalar() != name:
                    raise RuntimeError("Unexpected test schema")
            yield scoped
        finally:
            scoped.dispose()
            with root.begin() as conn:
                conn.execute(DropSchema(name, cascade=True))
    finally:
        root.dispose()
