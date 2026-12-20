from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import select

from app.models import DatasetItem, Document, LabelSet, ModelVersion, User
from app.scripts.init_demo import NAME, initialize, read_fixture
from app.services.deployment import state

FIXTURE = Path(__file__).parent / "fixtures" / "vi94.jsonl"


def test_fixed_source(tmp_path):
    assert len(read_fixture(FIXTURE)) == 80
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        read_fixture(bad)


def test_repeat(session_factory):
    engine = session_factory.kw["bind"]
    result = initialize(engine, FIXTURE)
    assert result["created"] and "Công nghệ" in result["probe"]
    assert initialize(engine, FIXTURE) == {**result, "created": False}
    with session_factory() as db:
        assert state(db, 1).active_id is None
        assert state(db, result["label_set_id"]).revision == 1
        assert db.query(User).one().role == "user"
        assert db.query(Document).count() == db.query(DatasetItem).count() == 80
        assert db.query(ModelVersion).one().status == "active"


def test_rollback(session_factory, storage_dir):
    with patch("app.scripts.init_demo.change", side_effect=ValueError("abort")):
        with pytest.raises(ValueError, match="abort"):
            initialize(session_factory.kw["bind"], FIXTURE)
    with session_factory() as db:
        assert db.scalar(select(LabelSet).where(LabelSet.name == NAME)) is None
        assert not db.query(Document).count()
        assert not db.query(ModelVersion).count()
    assert not any(p.is_file() for p in storage_dir.rglob("*"))
