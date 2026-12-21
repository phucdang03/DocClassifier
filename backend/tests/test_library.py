"""Sprint 15 • library acceptance tests."""

from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

from tests import samples
from tests.test_document_labels import put_labels, upload

pytest_plugins = ["tests.test_document_labels"]
ROOT = "/api/documents"


def vietnamese_pdf():
    # Give the sample's text layer an explicit Unicode map independent of system fonts.
    phrase = "Hợp đồng thuê nhà"
    pdf = PdfWriter(clone_from=PdfReader(BytesIO(samples.pdf_bytes(["ABCDEFGHIJKLMNOPQ"]))))
    font = pdf.pages[0]["/Resources"]["/Font"]["/F1"]
    mapping = "\n".join(f"<{i:02X}> <{ord(ch):04X}>" for i, ch in enumerate(phrase, 65))
    cmap = DecodedStreamObject()
    cmap.set_data(
        f"begincmap\n1 begincodespacerange\n<00> <FF>\nendcodespacerange\n{len(phrase)} beginbfchar\n{mapping}\nendbfchar\nendcmap".encode()
    )
    font[NameObject("/ToUnicode")] = pdf._add_object(cmap)
    out = BytesIO()
    pdf.write(out)
    return out.getvalue()


def test_pdf_private_search(client, user, other, admin):
    r = client.post(
        ROOT, headers=user, files={"file": ("A.pdf", vietnamese_pdf(), "application/pdf")}
    )
    assert r.status_code == 201
    for actor, count in [(user, 1), (admin, 0), (other, 0)]:
        result = client.get(ROOT, headers=actor, params={"search": "hop dong"}).json()
        assert result["total"] == len(result["items"]) == count
        if count:
            assert result["items"][0]["id"] == r.json()["id"]
            assert "Hợp đồng thuê nhà" in result["items"][0]["snippet"]


def test_literal_excerpt(client, user):
    upload(client, user, "mở đầu " * 90 + "ĐẶT\nCỌC 50% _" + " kết " * 80)
    for query in ["dat coc", "Đặt Cọc", "50% _"]:
        (item,) = client.get(ROOT, headers=user, params={"search": query}).json()["items"]
        assert "ĐẶT CỌC 50% _" in item["snippet"]
        assert len(item["snippet"]) <= len(query) + 110
    assert client.get(ROOT, headers=user, params={"search": "%X"}).json()["total"] == 0


def test_any_all_pages(client, user, labels):
    x, y = labels["Drama"], labels["Romance"]
    ids = []
    for i, group in enumerate([[x], [y], [x, y]]):
        ids.append(upload(client, user, f"Bài viết {i}"))
        assert put_labels(client, user, ids[-1], group).status_code == 200
    for mode, expected in [("any", ids), ("all", ids[-1:])]:
        seen = []
        for offset in range(4):
            result = client.get(
                ROOT,
                headers=user,
                params={
                    "label_id": [x, y, x],
                    "label_mode": mode,
                    "limit": 1,
                    "offset": offset,
                    "search": "bai viet",
                },
            ).json()
            assert result["total"] == len(expected)
            seen.extend(d["id"] for d in result["items"])
        assert sorted(seen) == expected


def test_organize_after_login(client, user, labels, admin, other):
    doc = upload(client, user)
    path = f"{ROOT}/{doc}"
    put_labels(client, user, doc, [labels["Drama"]])
    changes = {"filename": "Hồ sơ mới.txt", "folder": "Kế toán", "favorite": True}
    assert client.patch(path, headers=user, json=changes).status_code == 200
    for actor in [other, admin]:
        assert client.patch(path, headers=actor, json=changes).status_code == 404
        assert client.get(ROOT + "/folders", headers=actor).json() == []
    for invalid in [{"filename": " "}, {"folder": "../x"}, {"owner_id": 2}]:
        assert client.patch(path, headers=user, json=invalid).status_code == 422
    token = client.post(
        "/api/auth/login", data={"username": "user@example.com", "password": "password123"}
    ).json()["access_token"]
    current = {"Authorization": "Bearer " + token}
    assert client.get(ROOT + "/folders", headers=current).json() == ["Kế toán"]
    (item,) = client.get(
        ROOT, headers=current, params={"folder": "Kế toán", "favorite": True, "search": "ho so moi"}
    ).json()["items"]
    assert item["id"] == doc and item["labels"][0]["id"] == labels["Drama"]
    assert item["snippet"] is None
    assert (
        client.patch(path, headers=current, json={"folder": None, "favorite": False}).json()[
            "folder"
        ]
        is None
    )
    assert client.get(ROOT, headers=current, params={"favorite": True}).json()["total"] == 0
