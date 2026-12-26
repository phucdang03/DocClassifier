"""Chạy riêng bằng python -m pytest -q tests/verify_postgres.py trên PostgreSQL thử nghiệm."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi import HTTPException
from sqlalchemy.orm import sessionmaker

from app.models import User
from app.services.annotations import review_document, transition
from app.services.documents import claim_extraction, get_accessible_document, recover_expired
from tests.conftest import postgres_schema


def test_upgrade_rollback_and_claim(storage_dir):
    with postgres_schema(os.environ["TEST_POSTGRES_URL"]) as engine:

        def alembic(*args, fail=None):
            env = dict(os.environ, DATABASE_URL=engine.url.render_as_string(hide_password=False))
            run = subprocess.run(
                [sys.executable, "-m", "alembic", *args], capture_output=True, text=True, env=env
            )
            if fail:
                assert run.returncode and fail in run.stderr, run.stderr
            else:
                assert run.returncode == 0, run.stderr

        def sql(query):
            with engine.begin() as conn:
                result = conn.exec_driver_sql(query)
                return result.all() if result.returns_rows else None

        alembic("upgrade", "0004")
        sql("""
        INSERT INTO users(email,password_hash) VALUES ('test@example.org','unused');
        INSERT INTO documents(owner_id,filename,file_type,file_size,storage_path,content_hash,status)
        VALUES (1,'example.txt','txt',2,'example.txt','hash','extracting');
        INSERT INTO label_sets(name) VALUES ('Movies');
        INSERT INTO labels(name,label_set_id) VALUES ('Drama',1),('Drama',2);
        INSERT INTO datasets(label_set_id,name) VALUES (2,'sample');
        INSERT INTO dataset_versions(dataset_id,version) VALUES(1,1);
        INSERT INTO dataset_items(dataset_version_id,document_id,text_snapshot,split) VALUES (1,1,'sample','train');
        INSERT INTO dataset_item_labels(item_id,label_id,name_snapshot) VALUES (1,1,'Drama');
        INSERT INTO model_versions(label_set_id,dataset_version_id,version,algorithm,artifact_uri,preprocessing_version,config,metrics)
        VALUES(2,1,1,'test','sample','1','{}','{}');
        INSERT INTO model_version_labels(model_version_id,label_id,class_index,threshold) VALUES (1,2,0,0.5);
        """)
        alembic("upgrade", "head", fail="fk_dataset_item_labels_label_id_scope")
        assert sql("SELECT version_num FROM alembic_version") == [("0004",)]
        assert sql("SELECT label_id FROM dataset_item_labels") == [(1,)]
        sql("UPDATE dataset_item_labels SET label_id=2 WHERE item_id=1")
        alembic("upgrade", "0005")
        sql("""
        INSERT INTO users(email,password_hash,role) VALUES ('one@example.org','sample','reviewer'),('two@example.org','sample','admin');
        INSERT INTO document_labels(document_id,label_id,labeled_by) VALUES(1,1,1),(1,2,NULL);
        INSERT INTO document_contents(document_id,text,metadata) VALUES (1,'sample','{"source":"cmu_movie_summary_corpus"}');
        """)
        alembic("upgrade", "0007")
        alembic("upgrade", "0011")
        storage_dir.mkdir()
        source = storage_dir / "example.txt"
        source.write_bytes(b"sample")
        checks = [
            "SELECT to_jsonb(d) - 'folder' - 'favorite' - 'trashed_at' - 'purge_pending' - 'extraction_attempts' FROM documents d",
            "SELECT * FROM document_contents",
            "SELECT * FROM document_annotations ORDER BY label_set_id",
            "SELECT document_id,label_set_id,revision,action,status,labels,occurred_at FROM annotation_events ORDER BY label_set_id",
            "SELECT id,dataset_version_id,document_id,label_set_id,text_snapshot,split FROM dataset_items",
            "SELECT * FROM model_versions",
        ]
        before = [sql(query) for query in checks]
        alembic("upgrade", "head")
        alembic("check")
        assert sql("SELECT version_num FROM alembic_version") == [("0020",)]
        sql("""INSERT INTO action_plans(id,owner_id,expires,state,version,payload,results)
            VALUES ('test',1,1,'draft','test','{}','{}')""")
        alembic("downgrade", "0019", fail="Plan history exists")
        sql("DELETE FROM action_plans WHERE id='test'")
        sql("UPDATE documents SET extraction_attempts=1")
        alembic("downgrade", "0016", fail="Job history or pending work exists")
        sql("UPDATE documents SET extraction_attempts=NULL")
        assert sql("SELECT trashed_at,purge_pending FROM documents") == [(None, False)]
        sql("UPDATE documents SET trashed_at=now()")
        alembic("downgrade", "0015", fail="Trash is not empty")
        sql("UPDATE documents SET trashed_at=NULL")
        assert sql("SELECT folder,favorite FROM documents") == [(None, False)]
        sql("UPDATE documents SET favorite=true")
        alembic("downgrade", "0014", fail="Library metadata exists")
        sql("UPDATE documents SET favorite=false")
        assert source.read_bytes() == b"sample"
        assert [sql(query) for query in checks] == before
        assert sql("SELECT shared_text_sha256 FROM annotation_events") == [(None,), (None,)]
        assert sql("SELECT source_verified FROM dataset_versions") == [(False,)]
        assert sql("SELECT id,role FROM users ORDER BY id") == [
            (1, "user"),
            (2, "user"),
            (3, "admin"),
        ]
        # The concurrency case below requires two independent administrators.
        sql("UPDATE users SET role='admin' WHERE id=2")
        assert sql("SELECT label_id,source FROM document_labels ORDER BY label_id") == [
            (1, "manual"),
            (2, "imported"),
        ]
        assert sql(
            "SELECT label_set_id,status,revision FROM document_annotations ORDER BY label_set_id"
        ) == [(1, "in_progress", 1), (2, "in_progress", 1)]
        assert sql("SELECT labels->0->>'source' FROM annotation_events ORDER BY label_set_id") == [
            ("manual",),
            ("imported",),
        ]
        alembic("downgrade", "0005")
        assert sql("SELECT count(*) FROM document_labels") == [(2,)]
        for table in (
            "dataset_versions",
            "dataset_items",
            "dataset_item_labels",
            "model_version_labels",
        ):
            assert sql(f"SELECT label_set_id FROM {table}") == [(2,)]
        alembic("downgrade", "0004")
        assert sql("SELECT name_snapshot FROM dataset_item_labels") == [("Drama",)]
        alembic("upgrade", "head")
        assert sql("SELECT count(*) FROM label_sets WHERE owner_id IS NOT NULL") == [(0,)]
        sql("INSERT INTO label_sets(name, owner_id) VALUES ('Movies', 1)")
        alembic("downgrade", "0013", fail="Private sets exist")
        assert sql("SELECT owner_id FROM label_sets WHERE owner_id IS NOT NULL") == [(1,)]
        factory = sessionmaker(engine)
        with factory() as db:
            assert recover_expired(db) == 1
        barrier = Barrier(2)

        def attempt():
            with factory() as db:
                barrier.wait(timeout=10)
                return claim_extraction(db, 1)

        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [pool.submit(attempt) for _ in range(2)]
            tokens = [f.result(timeout=15) for f in attempts]
        assert sum(t is not None for t in tokens) == 1

        sql(
            "UPDATE documents SET status='extracted',extraction_token=NULL,extraction_started_at=NULL WHERE id=1"
        )
        with factory() as db:
            user = db.get(User, 1)
            doc = get_accessible_document(db, user, 1, for_update=True)
            transition(db, doc, 1, user, "submit", 1, share_for_training=True)

        def decide(uid, action):
            with factory() as db:
                user = db.get(User, uid)
                barrier.wait(timeout=10)
                try:
                    doc = review_document(db, user, 1, 1)
                    transition(db, doc, 1, user, action, 2, note="review")
                    return 200
                except HTTPException as exc:
                    return exc.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            votes = [pool.submit(decide, 2, "approve"), pool.submit(decide, 3, "reject")]
            first, second = sorted(t.result(timeout=15) for t in votes)
            assert first == 200 and second in (404, 409)
        assert sql("SELECT count(*) FROM annotation_events WHERE label_set_id=1") == [(3,)]
        assert sql("SELECT revision FROM document_annotations WHERE label_set_id=2") == [(1,)]


pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]


def test_concurrent_activation(client, case, pair):
    assert os.environ["TEST_POSTGRES_URL"]
    sync = Barrier(2)
    url = "/api/label-sets/1/deployment"

    def activate(mid):
        sync.wait(timeout=10)
        return client.post(
            url + "/activate",
            headers=case.admin,
            json=dict(expected_revision=0, model_id=mid, note="race"),
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(activate, pair))
    assert sorted(r.status_code for r in responses) == [200, 409]
    winner = next(r.json()["active_id"] for r in responses if r.status_code == 200)
    assert client.get(url, headers=case.admin).json() == dict(
        label_set_id=1, revision=1, active_id=winner
    )
    assert len(client.get(url + "/history", headers=case.admin).json()) == 1
    assert client.get(url + "/readiness", headers=case.admin).json()["model_id"] == winner


def test_incompatible_cloud_0007_is_blocked_before_migration():
    """Minimal incompatible signature, in a schema independent of GitHub's history."""
    with postgres_schema(os.environ["TEST_POSTGRES_URL"]) as engine:
        env = dict(os.environ, DATABASE_URL=engine.url.render_as_string(hide_password=False))
        with engine.begin() as db:
            db.exec_driver_sql("""
                CREATE TABLE alembic_version (version_num varchar(32) PRIMARY KEY);
                INSERT INTO alembic_version VALUES ('0007');
                CREATE TABLE document_annotations(document_id bigint, status text);
                INSERT INTO document_annotations VALUES (10,'saved');
            """)
        run = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            env=env,
        )
        assert run.returncode and "Incompatible 0007 schema" in run.stderr, run.stderr
        assert "Running upgrade" not in run.stderr
        with engine.begin() as db:
            assert db.exec_driver_sql("SELECT * FROM alembic_version").all() == [("0007",)]
            assert db.exec_driver_sql("SELECT * FROM document_annotations").all() == [(10, "saved")]


def test_0012_personal_edits_preserve_history_and_authorization():
    """TC12.2: pending, draft, submitted, approved, rejected, reopened and legacy."""
    from app.services.document_labels import set_document_labels

    with postgres_schema(os.environ["TEST_POSTGRES_URL"]) as engine:
        env = dict(os.environ, DATABASE_URL=engine.url.render_as_string(hide_password=False))

        def upgrade(target):
            subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", target], env=env, check=True
            )

        upgrade("0012")
        history = "SELECT * FROM annotation_events ORDER BY document_id,revision"
        with engine.begin() as db:
            db.exec_driver_sql("""
            INSERT INTO users(email,password_hash,role) VALUES ('owner@example.org','!','user'),('staff@example.org','!','admin');
            INSERT INTO labels(name,label_set_id) VALUES ('A',1),('B',1);
            INSERT INTO documents(owner_id,filename,file_type,file_size,storage_path,content_hash,status)
            SELECT 1,n||'.txt','txt',1,n||'.txt',n::text,'extracted' FROM generate_series(1,7) AS n;
            INSERT INTO document_contents(document_id,text,metadata)
            SELECT id,'abc','{}' FROM documents;
            INSERT INTO document_annotations(document_id,label_set_id,status,revision,completed_by,completed_at,
                    reviewed_by,reviewed_at,review_note,confirmed_empty,updated_at)
            SELECT n,1,state,rev,CASE WHEN state!='in_progress' THEN 1 END,
                CASE WHEN state!='in_progress' THEN now() END,
                CASE WHEN rev=2 AND state!='in_progress' THEN 2 END,
                CASE WHEN rev=2 AND state!='in_progress' THEN now() END,
                CASE WHEN state='rejected' THEN 'again' END,true,now()
            FROM (VALUES (2,'in_progress',1),(3,'completed',1),(4,'approved',2),(5,'rejected',2),
                         (6,'in_progress',2),(7,'approved',2)) AS old(n,state,rev);
            INSERT INTO annotation_events(document_id,label_set_id,revision,status,actor_id,action,
                    shared_text_sha256,confirmed_empty,occurred_at,labels)
            SELECT document_id,1,1,CASE WHEN document_id=2 THEN 'in_progress' ELSE 'completed' END,
                1,CASE WHEN document_id=2 THEN 'started' ELSE 'submitted' END,
                CASE WHEN document_id BETWEEN 3 AND 6 THEN
                    'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad' END,
                true,now(),'[]' FROM document_annotations;
            INSERT INTO annotation_events(document_id,label_set_id,revision,status,actor_id,action,confirmed_empty,occurred_at,labels)
            SELECT document_id,1,2,status,2,CASE WHEN document_id=6 THEN 'reopened' ELSE status END,true,now(),'[]'
            FROM document_annotations WHERE revision=2;
            """)
            before = db.exec_driver_sql(history).all()
        upgrade("head")
        with engine.begin() as db:
            assert db.exec_driver_sql(history).all() == before
            assert db.exec_driver_sql(
                "SELECT document_id,status FROM training_contributions ORDER BY document_id"
            ).all() == [(3, "completed"), (4, "approved"), (5, "rejected"), (6, "reopened")]
        factory = sessionmaker(engine)
        for doc_id, rev in [(1, 0), (2, 1), (3, 1), (5, 2), (6, 2), (7, 2)]:
            with factory() as db:
                user = db.get(User, 1)
                doc = get_accessible_document(db, user, doc_id, for_update=True)
                set_document_labels(db, doc, [1], user, 1, rev)
        tabs = Barrier(2)

        def save(label):
            with factory() as db:
                user = db.get(User, 1)
                tabs.wait(timeout=10)
                doc = get_accessible_document(db, user, 4, for_update=True)
                try:
                    set_document_labels(db, doc, [label], user, 1, 2)
                    return 200
                except HTTPException as exc:
                    return exc.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(save, [1, 2])) == [200, 409]
        with engine.begin() as db:
            assert (
                db.exec_driver_sql(
                    history.replace("ORDER BY", "WHERE action!='labels_changed' ORDER BY")
                ).all()
                == before
            )
            assert db.exec_driver_sql("SELECT count(*) FROM document_labels").scalar() == 7


def test_concurrent_plan(client, make_user, session_factory):
    from sqlalchemy import func, select

    from app.models import AnnotationEvent, Label
    from tests.test_document_labels import upload

    user = make_user(role="admin")
    ids = [upload(client, user, f"TC24 {i}") for i in range(2)]
    draft = client.post("/api/plans", headers=user, json=dict(query="TC24", label="Hồ sơ")).json()
    root = "/api/plans/" + draft["id"]
    version = draft["version"]
    key = client.post(
        root + "/confirm", headers=user, json=dict(version=version, document_ids=ids)
    ).json()["key"]
    barrier = Barrier(2)

    def execute(_):
        barrier.wait(timeout=10)
        return client.post(
            root + "/execute", headers=user, json=dict(version=version, key=key)
        ).json()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(execute, range(2)))
    assert [r["success"] for r in results] == [2, 2]
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(AnnotationEvent)) == 2
        assert db.scalar(select(func.count()).select_from(Label)) == 1
