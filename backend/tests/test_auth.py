def test_register_and_login(client):
    r = client.post(
        "/api/auth/register", json={"email": "A@Example.com", "password": "password123"}
    )
    assert r.status_code == 201
    assert r.json()["email"] == "a@example.com"  # chuẩn hóa chữ thường
    assert r.json()["role"] == "user"
    assert "password" not in r.text

    r = client.post(
        "/api/auth/login", data={"username": "a@example.com", "password": "password123"}
    )
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


def test_register_duplicate_email(client):
    body = {"email": "dup@example.com", "password": "password123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_register_rejects_short_password(client):
    r = client.post("/api/auth/register", json={"email": "a@example.com", "password": "123"})
    assert r.status_code == 422


def test_login_wrong_password(client):
    client.post("/api/auth/register", json={"email": "a@example.com", "password": "password123"})
    r = client.post("/api/auth/login", data={"username": "a@example.com", "password": "nope"})
    assert r.status_code == 401


def test_me_requires_valid_token(client, make_user):
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    )
    headers = make_user()
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "user@example.com"
