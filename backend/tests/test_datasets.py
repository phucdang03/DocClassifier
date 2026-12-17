import json
from collections import Counter

import pytest

from app.schemas.dataset import Build
from app.services.datasets import assign_splits
from tests.test_annotations import act, edit

pytest_plugins = ["tests.test_annotations"]
root = "/api/datasets"


def create(client, c, sid=1):
    response = client.post(root, headers=c.admin, json={"name": " Films ", "label_set_id": sid})
    assert response.status_code == 201, response.text
    return f"{root}/{response.json()['id']}/versions"


def test_permissions_and_validation(client, case):
    c = case
    body = {"name": "Films", "label_set_id": 1}
    assert client.get(root, headers=c.owner).status_code == 403
    assert client.post(root, headers=c.owner, json=body).status_code == 403
    path = create(client, c)
    assert client.post(root, headers=c.admin, json=body).status_code == 409
    assert client.get(root, headers=c.staff).json()[0]["name"] == "Films"
    assert client.post(path, headers=c.admin, json={"test_percent": 90}).status_code == 422
    assert client.post(path, headers=c.owner, json={}).status_code == 403


def test_snapshot(client, case):
    c = case
    path = create(client, c)
    edit(client, c, [c.a, c.b], 0)
    act(client, c, "submit", 1)
    assert client.post(path, headers=c.admin, json={}).status_code == 409
    act(client, c, "review", 2, c.staff, decision="approve")
    assert client.post(create(client, c, c.sid), headers=c.admin, json={}).status_code == 409
    res = client.post(path, headers=c.admin, json={})
    assert res.status_code == 201, res.text
    v = path + "/1"
    stats = client.get(v, headers=c.staff).json()
    assert stats["total"] == stats["splits"]["train"] == 1
    assert len(stats["labels"]) == 2
    before = client.get(v + "/items", headers=c.admin).json()
    assert client.get(v + "/export", headers=c.admin).status_code == 409
    assert client.post(v + "/freeze", headers=c.owner).status_code == 403
    assert client.post(v + "/freeze", headers=c.admin).json()["status"] == "frozen"
    assert client.delete(v, headers=c.admin).status_code == 409
    act(client, c, "reopen", 3, c.staff, note="Review")
    assert edit(client, c, [c.b], 4).status_code == 200
    assert client.post(path, headers=c.admin, json={}).status_code == 409
    assert client.get(v + "/items?split=test", headers=c.staff).json() == []
    assert json.loads(client.get(v + "/export", headers=c.admin).text) == before[0]
    assert len(before[0]["labels"]) == 2
    act(client, c, "submit", 5)
    act(client, c, "review", 6, c.staff, decision="approve")
    assert client.post(path, headers=c.admin, json={}).json()["version"] == 2
    assert client.delete(path + "/2", headers=c.admin).status_code == 204
    assert len(client.get(path, headers=c.admin).json()) == 1


def test_confirmed_empty(client, case):
    c = case
    path = create(client, c)
    act(client, c, "submit", 0, confirm_empty=True)
    act(client, c, "review", 1, c.staff, decision="approve")
    assert client.post(path, headers=c.admin, json={}).status_code == 409
    assert client.post(path, headers=c.admin, json={"include_empty": True}).status_code == 201
    assert client.get(path + "/1", headers=c.admin).json()["empty"] == 1


@pytest.mark.parametrize("n", [1, 3, 10, 100])
def test_splits(n):
    rows = [(i, str(i)) for i in range(n)]
    result = assign_splits(rows, Build())
    assert result == assign_splits(reversed(rows), Build())
    assert "train" in result.values()
    if n == 10:
        assert Counter(result.values()) == dict(train=8, validation=1, test=1)
    assert assign_splits(rows + [(n, " 0\n")], Build())[n] == result[0]
