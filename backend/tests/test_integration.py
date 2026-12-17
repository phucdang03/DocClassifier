from unittest.mock import patch

from sqlalchemy.exc import OperationalError

from app.models import ModelVersion, ModelVersionLabel
from app.services.datasets import iter_samples, samples
from app.services.model_loader import _deserialize
from tests.test_deployment import post

pytest_plugins = ["tests.test_annotations", "tests.test_training", "tests.test_deployment"]


def test_ready(client, session_factory):
    assert client.get("/ready").status_code == 200
    with patch.object(
        session_factory.class_, "execute", side_effect=OperationalError("test", {}, Exception())
    ):
        assert client.get("/ready").status_code == 503
        assert client.get("/health").status_code == 200


def test_frozen_iteration(client, pair, session_factory):
    with session_factory() as db:
        vid = db.get(ModelVersion, pair[0]).dataset_version_id
        for split in (None, "train", "test"):
            assert list(iter_samples(db, vid, split, 1)) == samples(db, vid, split, 0, 100)
        assert len(list(iter_samples(db, vid, batch_size=3))) == 2


def test_warm_cache_rechecks_metadata_and_file(client, case, pair, session_factory, storage_dir):
    _deserialize.cache_clear()
    post(client, case, "activate", 0, pair[0])
    url = "/api/predictions/preview"

    def preview():
        return client.post(url, headers=case.owner, json=dict(label_set_id=1, text="nội dung"))

    first = preview().json()
    assert preview().json() == first
    assert _deserialize.cache_info().hits >= 2
    with session_factory() as db:
        row = db.get(ModelVersionLabel, (pair[0], case.a))
        threshold = row.threshold
        row.threshold = 0.01
        db.commit()
        assert preview().status_code == 409
        row.threshold = threshold
        db.commit()
        path = storage_dir / db.get(ModelVersion, pair[0]).artifact_uri
    assert preview().json() == first
    path.write_bytes(b"tampered")
    assert preview().status_code == 409
    post(client, case, "activate", 1, pair[1])
    assert preview().json()["model_version_id"] == pair[1]
