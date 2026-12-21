import pytest
from sqlalchemy.exc import IntegrityError

from app.models.label import Label
from app.models.label_set import LabelSet


def test_label_names_scoped(session_factory):
    with session_factory() as db:
        assert db.get(LabelSet, 1).name == "Default"
        other = LabelSet(name="Business")
        db.add(other)
        db.flush()
        db.add_all([Label(name="Drama"), Label(name="Drama", label_set_id=other.id)])
        db.commit()
        db.add(Label(name="DRAMA"))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_create_label_set_permissions(client, make_user):
    user = make_user()
    admin = make_user(email="admin@example.com", role="admin")
    assert (
        client.post(
            "/api/label-sets", json={"name": "Business", "scope": "shared"}, headers=user
        ).status_code
        == 403
    )
    r = client.post("/api/label-sets", json={"name": "Business"}, headers=admin)
    assert r.status_code == 201
    sid = r.json()["id"]
    assert (
        client.post(
            "/api/labels", json={"name": "Report", "label_set_id": sid}, headers=admin
        ).status_code
        == 201
    )
    assert len(client.get(f"/api/labels?label_set_id={sid}", headers=user).json()) == 1
