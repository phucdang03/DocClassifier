from unicodedata import normalize

from tests.test_document_labels import upload

pytest_plugins = ["tests.test_annotations"]


def test_personal_names_and_isolation(client, case):
    c = case
    sets = "/api/label-sets"
    labels = "/api/labels"

    def create(actor):
        group = client.post(
            sets, headers=actor, json={"name": " Công   việc ", "scope": "personal"}
        ).json()
        assert group["name"] == "Công việc" and group["scope"] == "personal"
        sid = group["id"]
        label = client.post(
            labels, headers=actor, json={"label_set_id": sid, "name": "Hợp đồng"}
        ).json()
        return sid, label["id"]

    sid, lid = create(c.owner)
    for who in [c.other, c.admin]:
        other, second = create(who)
        assert sid != other and lid != second
        assert sid not in [x["id"] for x in client.get(sets, headers=who).json()]
        assert lid not in [x["id"] for x in client.get(labels, headers=who).json()]
        for path in [
            f"{labels}/{lid}",
            f"{labels}?label_set_id={sid}",
            f"/api/annotations?label_set_id={sid}",
            f"/api/annotations/stats?label_set_id={sid}",
        ]:
            assert client.get(path, headers=who).status_code == 404
        assert (
            client.patch(f"{labels}/{lid}", headers=who, json={"is_active": False}).status_code
            == 404
        )
        assert (
            client.post(labels, headers=who, json={"name": "x", "label_set_id": sid}).status_code
            == 404
        )
        doc = upload(client, who)
        assert (
            client.put(
                f"/api/documents/{doc}/labels", headers=who, json={"label_ids": [lid]}
            ).status_code
            == 422
        )
    assert client.delete(f"{labels}/{lid}?force=true", headers=c.admin).status_code == 404
    assert client.get(f"{labels}/stats?label_set_id={sid}", headers=c.admin).status_code == 404
    assert lid not in [
        x["label_id"] for x in client.get(labels + "/stats", headers=c.admin).json()["labels"]
    ]
    assert (
        client.post(
            "/api/datasets", headers=c.admin, json={"name": "a", "label_set_id": sid}
        ).status_code
        == 404
    )
    assert (
        client.post(sets, headers=c.owner, json={"name": normalize("NFD", "CÔNG VIỆC")}).status_code
        == 409
    )
    assert (
        client.post(
            labels,
            headers=c.owner,
            json={"name": normalize("NFD", "HỢP  ĐỒNG"), "label_set_id": sid},
        ).status_code
        == 409
    )
    assert client.post(sets, headers=c.owner, json={"name": "a", "owner_id": 2}).status_code == 422


def test_archive_restore_and_history(client, case):
    c = case
    sid = client.post("/api/label-sets", headers=c.owner, json={"name": "Công việc"}).json()["id"]
    lid = client.post(
        "/api/labels", headers=c.owner, json={"name": "Hợp đồng", "label_set_id": sid}
    ).json()["id"]
    url = f"/api/labels/{lid}"
    edit = c.root + f"/labels?label_set_id={sid}"
    ann = c.root + f"/annotations/{sid}"
    assert client.put(edit, headers=c.owner, json={"label_ids": [lid]}).status_code == 200
    assert (
        client.patch(
            url, headers=c.owner, json={"name": "Thuê nhà", "is_active": False}
        ).status_code
        == 200
    )
    assert client.get(edit, headers=c.owner).json()[0]["name"] == "Thuê nhà"
    assert [
        e["labels"][0]["name"]
        for e in client.get(ann + "/history", headers=c.owner).json()["items"]
    ] == ["Thuê nhà", "Hợp đồng"]
    assert (
        client.post(
            ann + "/submit",
            headers=c.owner,
            json={"expected_revision": 2, "share_for_training": True},
        ).status_code
        == 403
    )
    second = upload(client, c.owner, "second")
    path = f"/api/documents/{second}/labels?label_set_id={sid}"
    assert client.put(path, headers=c.owner, json={"label_ids": [lid]}).status_code == 422
    assert client.patch(url, headers=c.owner, json={"is_active": True}).status_code == 200
    assert client.put(path, headers=c.owner, json={"label_ids": [lid]}).status_code == 200
    assert client.put(c.edit, headers=c.owner, json={"label_ids": [c.a]}).status_code == 200
    assert (
        client.patch(f"/api/labels/{c.a}", headers=c.admin, json={"is_active": False}).status_code
        == 200
    )
    assert client.get(c.edit, headers=c.owner).json()[0]["label_id"] == c.a
    assert client.get(edit, headers=c.owner).json()[0]["label_id"] == lid
    assert (
        client.put(
            f"/api/documents/{second}/labels?label_set_id=1",
            headers=c.owner,
            json={"label_ids": [c.a]},
        ).status_code
        == 422
    )
    assert client.get(c.root, headers=c.admin).status_code == 404
