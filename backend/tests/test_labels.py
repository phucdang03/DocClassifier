import pytest


@pytest.fixture()
def admin(make_user):
    return make_user("admin@example.com", role="admin")


@pytest.fixture()
def user(make_user):
    return make_user("user@example.com")


def create(client, headers, **overrides):
    body = {"name": "Romance", "description": "Chuyện tình cảm", **overrides}
    return client.post("/api/labels", json=body, headers=headers)


def test_requires_login(client):
    assert client.get("/api/labels").status_code == 401
    assert client.post("/api/labels", json={"name": "x"}).status_code == 401


def test_admin_creates_label_with_defaults(client, admin):
    r = create(client, admin)
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Romance"
    assert data["threshold"] == 0.5
    assert data["is_active"] is True


def test_normal_user_can_read_but_not_write(client, admin, user):
    label_id = create(client, admin).json()["id"]
    assert client.get("/api/labels", headers=user).status_code == 200
    assert client.get(f"/api/labels/{label_id}", headers=user).status_code == 200
    assert create(client, user, name="Drama").status_code == 403
    assert (
        client.patch(f"/api/labels/{label_id}", json={"threshold": 0.7}, headers=user).status_code
        == 403
    )
    assert client.delete(f"/api/labels/{label_id}", headers=user).status_code == 403


def test_admin_can_write(client, make_user):
    admin = make_user("rev@example.com", role="admin")
    assert create(client, admin).status_code == 201


def test_duplicate_name_is_case_insensitive(client, admin):
    assert create(client, admin, name="Romance").status_code == 201
    assert create(client, admin, name="  romance ").status_code == 409


@pytest.mark.parametrize(
    "bad", [{"threshold": 1.5}, {"threshold": -0.1}, {"name": "   "}, {"name": "x" * 101}]
)
def test_validation(client, admin, bad):
    assert create(client, admin, **bad).status_code == 422


def test_get_missing_label(client, admin):
    assert client.get("/api/labels/999", headers=admin).status_code == 404


def test_partial_update(client, admin):
    label = create(client, admin).json()
    r = client.patch(f"/api/labels/{label['id']}", json={"threshold": 0.7}, headers=admin)
    assert r.status_code == 200
    assert r.json()["threshold"] == 0.7
    assert r.json()["name"] == "Romance"  # field không gửi thì giữ nguyên
    assert r.json()["description"] == "Chuyện tình cảm"


def test_update_can_clear_description(client, admin):
    label = create(client, admin).json()
    r = client.patch(f"/api/labels/{label['id']}", json={"description": None}, headers=admin)
    assert r.status_code == 200
    assert r.json()["description"] is None


def test_update_rejects_null_for_required_fields(client, admin):
    label = create(client, admin).json()
    r = client.patch(f"/api/labels/{label['id']}", json={"name": None}, headers=admin)
    assert r.status_code == 422


def test_update_name_conflict_but_same_name_ok(client, admin):
    a = create(client, admin, name="Romance").json()
    b = create(client, admin, name="Drama").json()
    assert (
        client.patch(f"/api/labels/{b['id']}", json={"name": "romance"}, headers=admin).status_code
        == 409
    )
    # đổi thành chính tên của mình (khác hoa thường) thì được
    assert (
        client.patch(f"/api/labels/{a['id']}", json={"name": "ROMANCE"}, headers=admin).status_code
        == 200
    )


def test_list_and_active_filter(client, admin, user):
    create(client, admin, name="Romance")
    create(client, admin, name="Comedy", is_active=False)
    names = [label["name"] for label in client.get("/api/labels", headers=user).json()]
    assert names == ["Comedy", "Romance"]  # sắp xếp theo tên
    active = [
        label["name"] for label in client.get("/api/labels?active_only=true", headers=user).json()
    ]
    assert active == ["Romance"]


def test_delete(client, admin):
    label_id = create(client, admin).json()["id"]
    assert client.delete(f"/api/labels/{label_id}", headers=admin).status_code == 204
    assert client.get(f"/api/labels/{label_id}", headers=admin).status_code == 404
    assert client.delete(f"/api/labels/{label_id}", headers=admin).status_code == 404
