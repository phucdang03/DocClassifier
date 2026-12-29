"""Isolated loopback-only backend for Playwright. Never use the configured database."""

import os
import secrets
import subprocess
import sys
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread


def main():
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        os.environ.update(
            DATABASE_URL="sqlite:///" + (Path(tmp) / "test.db").as_posix(),
            SECRET_KEY=secrets.token_hex(32),
            STORAGE_DIR=tmp,
            ORIGINAL_STORE="disk",
            LAB_LOG_GROUP="",
            LLM_ENABLED="true",
            LLM_API_KEY="fake-key",
            LLM_INPUT_USD_PER_MILLION="1",
            LLM_OUTPUT_USD_PER_MILLION="2",
            LLM_DAILY_CALLS="5",
            LLM_DAILY_MICRO_USD="50000",
        )
        import uvicorn
        from fastapi.testclient import TestClient
        from sqlalchemy import event

        from app.core.database import Base, SessionLocal, engine
        from app.core.security import hash_password
        from app.main import app
        from app.models import Document, Label, User
        from app.services import analysis
        from tests.conftest import postgres_schema
        from tests.test_document_labels import upload

        async def simulate(excerpt, prompt=None):
            import json

            if prompt:
                request = json.loads(excerpt)
                if "passages" in request:
                    return json.dumps(
                        {
                            "groups": [
                                {
                                    "topic": "money",
                                    "indices": [p["index"] for p in request["passages"][:4]],
                                }
                            ]
                        }
                    )
                return json.dumps({"sources": request["sources"][:1]})
            assert excerpt == "Hợp đồng thuê căn hộ"
            return json.dumps(
                dict(
                    document_type=dict(value="Hợp đồng", quote=excerpt),
                    labels=None,
                    amount=None,
                    currency=None,
                    expiry=None,
                )
            )

        analysis.request_model = simulate
        # Only the dedicated browser fixture fails on the first write.
        from sqlalchemy.exc import SQLAlchemyError

        from app.services import plans

        apply_item = plans.apply_item
        failed_plans = set()

        def simulate_write(db, plan, key):
            if (
                plan.id not in failed_plans
                and db.get(Document, int(key)).filename == "thu-lai-27.txt"
            ):
                failed_plans.add(plan.id)
                raise SQLAlchemyError("TC27.3")
            return apply_item(db, plan, key)

        plans.apply_item = simulate_write

        if url := os.getenv("TEST_POSTGRES_URL"):
            pg = stack.enter_context(postgres_schema(url))
            env = dict(os.environ, DATABASE_URL=pg.url.render_as_string(hide_password=False))
            subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True
            )
            SessionLocal.configure(bind=pg)
        else:

            @event.listens_for(engine, "connect")
            def enable_fk(conn, _):
                conn.execute("PRAGMA foreign_keys=ON")

            Base.metadata.create_all(engine)
        with SessionLocal() as db:
            for role in ["admin", "user"]:
                db.add(
                    User(
                        email=role + "@example.org",
                        role=role,
                        password_hash=hash_password("test-password"),
                    )
                )
            db.add_all([Label(name="Kinh tế"), Label(name="Giáo dục")])
            db.commit()
        from app.core.config import settings

        settings.inline_extraction = True
        with TestClient(app) as client:

            def login(role):
                token = client.post(
                    "/api/auth/login",
                    data=dict(username=role + "@example.org", password="test-password"),
                ).json()["access_token"]
                return {"Authorization": "Bearer " + token}

            owner, admin = map(login, ["user", "admin"])
            for i, text in enumerate(
                ["thị trường kinh tế đầu tư", "giáo dục học sinh trường học"], 1
            ):
                doc = upload(client, owner, text)
                with SessionLocal() as db:
                    db.get(Document, doc).filename = text.capitalize() + ".txt"
                    db.commit()
                base = f"/api/documents/{doc}"
                client.put(
                    base + "/labels?label_set_id=1", headers=owner, json={"label_ids": [i]}
                ).raise_for_status()
                client.post(
                    base + "/annotations/1/submit",
                    headers=owner,
                    json={"expected_revision": 1, "share_for_training": True},
                ).raise_for_status()
                client.post(
                    base + "/annotations/1/review",
                    headers=admin,
                    json={"expected_revision": 2, "decision": "approve"},
                ).raise_for_status()

            def post(path, data):
                client.post("/api/" + path, headers=admin, json=data).raise_for_status()

            post("datasets", dict(name="Tài liệu mẫu", label_set_id=1))
            post("datasets/1/versions", {})
            post("datasets/1/versions/1/freeze", {})
            post("datasets/1/versions/1/train", {})
            post(
                "label-sets/1/deployment/activate",
                dict(model_id=1, expected_revision=0, note="Kiểm thử"),
            )
            # Extra documents exercise the queue and daily activity without changing the frozen set.
            for i, (name, age) in enumerate(
                [
                    ("Báo cáo thị trường", 1),
                    ("Kế hoạch học kỳ", 1),
                    ("Tổng hợp đầu tư", 1),
                    ("Khảo sát giáo dục", 1),
                    ("Hồ sơ đào tạo", 2),
                    ("Biên bản họp", 2),
                    ("Đề án học bổng", 3),
                    ("Ngân sách quý", 3),
                    ("Báo cáo tài chính", 3),
                    ("Nghiên cứu thị trường", 4),
                    ("Thống kê tuyển sinh", 5),
                    ("Đánh giá dự án", 5),
                    ("Chương trình học", 6),
                ]
            ):
                doc = upload(client, owner, name)
                with SessionLocal() as db:
                    row = db.get(Document, doc)
                    row.filename = name + ".txt"
                    row.created_at = datetime.now(timezone.utc) - timedelta(days=age)
                    db.commit()
                if i < 9:
                    client.put(
                        f"/api/documents/{doc}/labels?label_set_id=1",
                        headers=owner,
                        json={"label_ids": [i % 2 + 1]},
                    ).raise_for_status()
                if i < 5:
                    client.post(
                        f"/api/documents/{doc}/annotations/1/submit",
                        headers=owner,
                        json={"expected_revision": 1, "share_for_training": True},
                    ).raise_for_status()
        # Simulate shutdown after commit, before the background task claims the file.
        from io import BytesIO

        from fastapi import UploadFile
        from sqlalchemy import select

        from app.services.documents import save_upload

        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == "user@example.org"))
            source = UploadFile(filename="retry092.txt", file=BytesIO(b"Recovery sample 092"))
            interrupted = save_upload(db, user, source)
            interrupted.created_at = datetime.now(timezone.utc) - timedelta(days=1)
            db.commit()
        settings.inline_extraction = False
        server = uvicorn.Server(
            uvicorn.Config(
                app, host="127.0.0.1", port=int(os.environ["TEST_API_PORT"]), access_log=False
            )
        )

        def shutdown_on_eof():
            sys.stdin.buffer.read()
            server.should_exit = True

        Thread(target=shutdown_on_eof, daemon=True).start()
        try:
            server.run()
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
