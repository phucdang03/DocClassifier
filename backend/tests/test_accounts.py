from app.models.user import User

BASE = "/api/auth/"


def test_lock_and_audit(client, make_user):
    user = make_user()
    admin = make_user("a@example.org", role="admin")
    assert client.get(BASE + "users", headers=user).status_code == 403
    assert client.get(BASE + "events", headers=user).status_code == 403
    rows = client.get(BASE + "users", headers=admin).json()
    assert len(rows) == 2 and "password_hash" not in rows[0]

    def lock(actor, uid, value):
        return client.post(BASE + f"users/{uid}/lock", headers=actor, json={"locked": value})

    assert lock(user, 1, True).status_code == 403
    assert lock(admin, 2, True).status_code == 403
    assert lock(admin, 1, True).status_code == 204
    assert client.get(BASE + "me", headers=user).status_code == 401
    assert lock(admin, 1, False).status_code == 204
    assert client.get(BASE + "me", headers=user).status_code == 401
    assert client.get(BASE + "events", headers=admin).json()[0]["action"] == "unlocked"


def test_reset(client, make_user):
    user = make_user()
    admin = make_user("a@example.org", role="admin")
    url = BASE + "users/1/code"
    assert client.post(url, headers=admin).status_code == 409
    request = client.post(BASE + "forgot", json={"email": "user@example.com"})
    assert request.status_code == 202
    assert (
        request.json() == client.post(BASE + "forgot", json={"email": "nobody@example.org"}).json()
    )
    assert client.post(url, headers=user).status_code == 403
    code = client.post(url, headers=admin).json()["code"]
    payload = dict(code=code, password="password456")
    assert client.post(BASE + "reset", json=payload).status_code == 204
    assert client.post(BASE + "reset", json=payload).status_code == 400
    assert client.get(BASE + "me", headers=user).status_code == 401
    audit = client.get(BASE + "events", headers=admin).text
    assert code not in audit and "password456" not in audit
    assert (
        client.post(
            BASE + "login", data=dict(username="user@example.com", password="password456")
        ).status_code
        == 200
    )


def test_rotation(client, make_user):
    make_user()
    body = client.post(
        BASE + "login", data=dict(username="user@example.com", password="password123")
    ).json()
    sid = body["session_id"]
    name = "dc_refresh_" + sid
    original = client.cookies.get(name)
    headers = {"X-Doc-Session": sid}
    assert client.post(BASE + "refresh").status_code == 401
    refreshed = client.post(BASE + "refresh", headers=headers)
    assert refreshed.status_code == 200
    assert original != client.cookies.get(name)
    auth = {"Authorization": "Bearer " + refreshed.json()["access_token"]}
    assert (
        client.post(
            BASE + "refresh", headers={**headers, "Cookie": name + "=" + original}
        ).status_code
        == 401
    )
    assert client.post(BASE + "logout", headers=auth).status_code == 204
    assert client.get(BASE + "me", headers=auth).status_code == 401
    assert client.post(BASE + "refresh", headers=headers).status_code == 401


def test_change(client, make_user):
    user = make_user()
    payload = dict(current="wrong", password="password456")
    assert client.post(BASE + "password", headers=user, json=payload).status_code == 400
    payload["current"] = "password123"
    assert client.post(BASE + "password", headers=user, json=payload).status_code == 204
    assert client.get(BASE + "me", headers=user).status_code == 401


def test_login_limit(client, make_user, session_factory):
    make_user()

    def login():
        return client.post(BASE + "login", data=dict(username="user@example.com", password="wrong"))

    for _ in range(5):
        assert login().status_code == 401
    assert login().status_code == 429
    with session_factory() as db:
        db.get(User, 1).failed_since -= 301
        db.commit()
    assert login().status_code == 401


def test_long_password(client):
    password = "ấ" * 30
    response = client.post(BASE + "register", json=dict(email="u@example.org", password=password))
    assert response.status_code == 422 and password not in response.text
