"""Test script nạp CMU Movie Summary Corpus, dùng dữ liệu mô phỏng đúng định dạng README."""

import gzip
import json
import tarfile
import unicodedata
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.core.config import settings
from app.models.document import Document, DocumentContent
from app.models.document_label import DocumentLabel
from app.models.label import Label
from app.scripts import import_cmu_movies as imp
from app.scripts.import_cmu_movies import main, parse_genres


def story(tag: str) -> str:
    return (
        f"Plot of {tag}. " + "A long and winding story unfolds across many scenes. " * 6
    ).strip()


def genres(*names: str) -> str:
    return json.dumps({f"/m/0{i:03d}": n for i, n in enumerate(names)})


NFD_VN = unicodedata.normalize("NFD", "Chuyện tình lãng mạn của cô gái. " * 8)

# (wiki_id, name, genres_json, summary or None nếu thiếu tóm tắt)
MOVIES = [
    ("1", "Love Story", genres("Romance Film", "Drama"), story("love")),
    ("2", "Big Laughs", genres("Comedy"), story("laughs")),
    ("3", "AC/DC Night", genres("Comedy", "Romance Film"), story("acdc")),
    ("4", "Dark House", genres("Horror", "Thriller", "Black-and-white"), story("dark")),
    ("5", "No Genre Tagged", "{}", story("nogenre")),
    ("6", "Silent Only", genres("Silent film", "Black-and-white"), story("silent")),
    ("7", "Short Summary", genres("Drama"), "Too short."),
    ("8", "Missing Summary", genres("Drama"), None),
    ("9", "Twin Of Love", genres("Drama"), story("love")),  # trùng nội dung với phim 1
    ("10", "Café Việt", genres("Drama"), NFD_VN),
]


def write_dataset(folder: Path, movies=MOVIES, genres_override: str | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    meta = [
        "\t".join(
            [
                i,
                f"/m/{i}",
                name,
                "2000-01-01",
                "",
                "100.0",
                "{}",
                "{}",
                genres_override if genres_override is not None else g,
            ]
        )
        for i, name, g, _ in movies
    ]
    plots = [f"{i}\t{s}" for i, _, _, s in movies if s is not None]
    (folder / "movie.metadata.tsv").write_text("\n".join(meta) + "\n", encoding="utf-8")
    (folder / "plot_summaries.txt").write_text("\n".join(plots) + "\n", encoding="utf-8")
    return folder


@pytest.fixture()
def dataset(tmp_path):
    return write_dataset(tmp_path / "MovieSummaries")


@pytest.fixture()
def owner(client, make_user):
    make_user("owner@example.com")
    return "owner@example.com"


def run(dataset, session_factory, *extra, owner="owner@example.com"):
    argv = ["--source", str(dataset), "--min-count", "1", *extra]
    if owner:
        argv += ["--owner", owner]
    return main(argv, session_factory=session_factory)


def table(session_factory, model):
    with session_factory() as db:
        return db.scalars(select(model)).all()


def labels_by_doc(session_factory):
    """{tên phim: {tên label}}"""
    with session_factory() as db:
        rows = db.execute(
            select(DocumentContent.title, Label.name)
            .join(DocumentLabel, DocumentLabel.document_id == DocumentContent.document_id)
            .join(Label, Label.id == DocumentLabel.label_id)
        ).all()
    result: dict[str, set] = {}
    for title, name in rows:
        result.setdefault(title, set()).add(name)
    return result


# ---------------------------------------------------------------- đọc định dạng


def test_parse_genres_formats():
    assert parse_genres('{"/m/1": "Drama", "/m/2": "Black-and-white"}') == [
        "Drama",
        "Black-and-white",
    ]
    assert parse_genres("{}") == [] and parse_genres("") == []
    # JSON bị cắt cụt vẫn đọc được bằng regex dự phòng
    assert parse_genres('{"/m/1": "Drama", "/m/2": "Comedy"') == ["Drama", "Comedy"]


def test_malformed_genre_column_aborts(tmp_path, session_factory, owner, capsys):
    folder = write_dataset(tmp_path / "bad", genres_override="this is not a genre dict")
    assert run(folder, session_factory) == 2
    assert "định dạng" in capsys.readouterr().err
    assert table(session_factory, Document) == []


def test_list_genres(dataset, capsys):
    assert main(["--source", str(dataset), "--list-genres"]) == 0
    out = capsys.readouterr().out
    assert "Drama" in out and "Romance Film" in out
    black_and_white = next(
        label for label in out.splitlines() if label.startswith("Black-and-white")
    )
    assert "không phải nội dung" in black_and_white


# ---------------------------------------------------------------- nạp dữ liệu


def test_import_documents_labels_and_content(dataset, session_factory, owner):
    assert run(dataset, session_factory) == 0

    docs = {d.filename: d for d in table(session_factory, Document)}
    # Loại: 5 (không có thể loại), 6 (thể loại không chọn), 7 (ngắn), 8 (thiếu tóm tắt),
    # 9 (trùng nội dung với phim 1). Còn lại 5 phim.
    assert set(docs) == {
        "Love Story.txt",
        "Big Laughs.txt",
        "AC-DC Night.txt",
        "Dark House.txt",
        "Café Việt.txt",
    }

    love = docs["Love Story.txt"]
    assert love.status == "extracted" and love.file_type == "txt"
    assert (settings.storage_dir / love.storage_path).read_text(encoding="utf-8") == story("love")

    assert labels_by_doc(session_factory) == {
        "Love Story": {"Romance", "Drama"},
        "Big Laughs": {"Comedy"},
        "AC/DC Night": {"Comedy", "Romance"},
        "Dark House": {"Horror", "Thriller"},  # Black-and-white không nằm trong label chọn
        "Café Việt": {"Drama"},
    }
    assert all(
        dl.labeled_by is None for dl in table(session_factory, DocumentLabel)
    )  # nhãn nhập, không phải người gán

    with session_factory() as db:
        content = db.get(DocumentContent, love.id)
    assert content.meta["source"] == "cmu_movie_summary_corpus"
    assert content.meta["wikipedia_id"] == "1"
    assert content.meta["freebase_genres"] == ["Romance Film", "Drama"]  # giữ thể loại gốc


def test_text_is_normalized_to_nfc(dataset, session_factory, owner):
    run(dataset, session_factory)
    with session_factory() as db:
        text = db.scalar(select(DocumentContent.text).where(DocumentContent.title == "Café Việt"))
    assert text == unicodedata.normalize("NFC", text) and "Chuyện" in text


def test_rerun_is_idempotent(dataset, session_factory, owner, storage_dir):
    run(dataset, session_factory)
    files = len(list((storage_dir / "uploads").iterdir()))
    run(dataset, session_factory)
    assert len(table(session_factory, Document)) == 5
    assert len(table(session_factory, DocumentLabel)) == 8
    assert len(table(session_factory, Label)) == 5
    assert len(list((storage_dir / "uploads").iterdir())) == files


def test_dry_run_writes_nothing(dataset, session_factory, storage_dir, capsys):
    assert run(dataset, session_factory, "--dry-run", owner=None) == 0
    out = capsys.readouterr().out
    assert "5 tài liệu sẽ được nạp" in out and "dry-run" in out
    assert table(session_factory, Document) == [] and table(session_factory, Label) == []
    assert not (storage_dir / "uploads").exists()


def test_missing_owner(dataset, session_factory, capsys):
    assert run(dataset, session_factory, owner="nobody@example.com") == 2
    assert "nobody@example.com" in capsys.readouterr().err
    assert table(session_factory, Label) == [] and table(session_factory, Document) == []


def test_owner_is_required_without_dry_run(dataset, session_factory, capsys):
    assert run(dataset, session_factory, owner=None) == 2
    assert "--owner" in capsys.readouterr().err


# ---------------------------------------------------------------- chọn thể loại


def test_unknown_explicit_genre_is_error_with_suggestion(dataset, session_factory, owner, capsys):
    assert run(dataset, session_factory, "--genres", "Dramaa,Comedy") == 2
    err = capsys.readouterr().err
    assert "Dramaa" in err and "Drama" in err
    assert table(session_factory, Document) == []


def test_genre_matching_ignores_case(dataset, session_factory, owner):
    assert run(dataset, session_factory, "--genres", "romance film,DRAMA") == 0
    assert set(labels_by_doc(session_factory)["Love Story"]) == {"Romance", "Drama"}


def test_rename_and_merge_genres(dataset, session_factory, owner):
    run(dataset, session_factory, "--genres", "Comedy,Romance Film=Love,Drama=Love")
    got = labels_by_doc(session_factory)
    assert got["Love Story"] == {"Love"}  # hai thể loại gộp thành một label
    assert got["AC/DC Night"] == {"Comedy", "Love"}
    assert {label.name for label in table(session_factory, Label)} == {"Comedy", "Love"}


def test_min_count_drops_rare_genres(dataset, session_factory, owner, capsys):
    argv = ["--source", str(dataset), "--min-count", "2", "--owner", owner]
    assert main(argv, session_factory=session_factory) == 0
    assert "Bỏ 'Horror'" in capsys.readouterr().out
    assert {label.name for label in table(session_factory, Label)} == {"Drama", "Romance", "Comedy"}
    assert "Dark House" not in labels_by_doc(session_factory)  # chỉ còn thể loại bị bỏ -> loại


def test_include_unlabeled(dataset, session_factory, owner):
    run(dataset, session_factory, "--include-unlabeled")
    titles = {d.title for d in table(session_factory, DocumentContent)}
    assert {"No Genre Tagged", "Silent Only"} <= titles
    assert "No Genre Tagged" not in labels_by_doc(session_factory)


def test_existing_label_is_reused_case_insensitively(dataset, session_factory, owner):
    with session_factory() as db:
        db.add(Label(name="romance", description="của tôi", threshold=0.7))
        db.commit()
    run(dataset, session_factory)
    romance = [
        label for label in table(session_factory, Label) if label.name.casefold() == "romance"
    ]
    assert len(romance) == 1 and romance[0].threshold == 0.7 and romance[0].description == "của tôi"
    with session_factory() as db:
        used = db.scalar(
            select(func.count())
            .select_from(DocumentLabel)
            .where(DocumentLabel.label_id == romance[0].id)
        )
    assert used == 2


# ---------------------------------------------------------------- lấy mẫu


def test_limit_is_reproducible(tmp_path):
    many = [(str(i), f"Movie {i}", genres("Drama"), story(str(i))) for i in range(1, 101)]
    movies = imp.load_movies(write_dataset(tmp_path / "many", many), min_chars=20)
    gmap = {"Drama": "Drama"}

    def pick(seed):
        return [
            m.wiki_id
            for m in imp.select_movies(movies, gmap, include_unlabeled=False, limit=10, seed=seed)
        ]

    assert pick(1) == pick(1) and len(pick(1)) == 10
    assert pick(1) != pick(2)


# ---------------------------------------------------------------- nguồn dữ liệu


def test_source_tar_gz_and_loose_gz_files(dataset, tmp_path, session_factory, owner):
    tar_path = tmp_path / "MovieSummaries.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tf:
        for name in ("movie.metadata.tsv", "plot_summaries.txt"):
            tf.add(dataset / name, arcname=f"MovieSummaries/{name}")
    assert run(tar_path, session_factory) == 0
    assert len(table(session_factory, Document)) == 5

    gz_dir = tmp_path / "gz"
    gz_dir.mkdir()
    for name in ("movie.metadata.tsv", "plot_summaries.txt"):
        (gz_dir / f"{name}.gz").write_bytes(gzip.compress((dataset / name).read_bytes()))
    movies = imp.load_movies(gz_dir, min_chars=200)
    assert len(movies) == 8  # phim có tóm tắt đủ dài (1,2,3,4,5,6,9,10)


def test_missing_source(tmp_path, session_factory, capsys):
    assert main(["--source", str(tmp_path / "nope"), "--list-genres"]) == 2
    assert "--source" in capsys.readouterr().err


# ---------------------------------------------------------------- an toàn khi lỗi


def test_failure_rolls_back_and_removes_files(
    dataset, session_factory, owner, storage_dir, monkeypatch
):
    real = imp.DocumentContent
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] == 3:
            raise RuntimeError("lỗi giữa chừng")
        return real(*a, **k)

    monkeypatch.setattr(imp, "DocumentContent", flaky)
    with pytest.raises(RuntimeError):
        run(dataset, session_factory)
    assert table(session_factory, Document) == []
    assert table(session_factory, DocumentLabel) == []
    uploads = storage_dir / "uploads"
    assert not uploads.exists() or list(uploads.iterdir()) == []  # không để file mồ côi


# ---------------------------------------------------------------- tích hợp với API


def test_imported_data_works_through_api(client, dataset, session_factory, make_user):
    admin = make_user("admin@example.com", role="admin")
    assert run(dataset, session_factory, owner="admin@example.com") == 0

    stats = client.get("/api/labels/stats", headers=admin).json()
    assert stats["total_extracted_documents"] == 5 and stats["unlabeled_documents"] == 0
    assert {label["name"]: label["labeled_documents"] for label in stats["labels"]} == {
        "Drama": 2,
        "Comedy": 2,
        "Romance": 2,
        "Horror": 1,
        "Thriller": 1,
    }

    items = client.get("/api/documents?limit=100", headers=admin).json()["items"]
    love = next(d for d in items if d["filename"] == "Love Story.txt")
    assert {label["name"] for label in love["labels"]} == {"Romance", "Drama"}
    content = client.get(f"/api/documents/{love['id']}/content", headers=admin).json()
    assert content["title"] == "Love Story" and content["text"] == story("love")

    # tài liệu nạp vào xóa được như tài liệu thường (xóa cả file)
    path = settings.storage_dir / next(
        d.storage_path for d in table(session_factory, Document) if d.id == love["id"]
    )
    assert path.exists()
    assert client.delete(f"/api/documents/{love['id']}", headers=admin).status_code == 204
    assert path.exists()
    assert (
        client.delete(f"/api/documents/{love['id']}/purge?confirm=true", headers=admin).status_code
        == 200
    )
    assert not path.exists()


def test_cmu_target_scope(dataset, session_factory, owner):
    from app.models.label_set import LabelSet

    with session_factory() as db:
        db.add(Label(name="Drama"))
        scope = LabelSet(name="Movie genres")
        db.add(scope)
        db.commit()
    assert run(dataset, session_factory, "--label-set-id", str(scope.id)) == 0
    with session_factory() as db:
        used = db.scalars(
            select(Label).join(DocumentLabel, DocumentLabel.label_id == Label.id)
        ).all()
        assert len(used) > 0 and {label.label_set_id for label in used} == {scope.id}
    assert run(dataset, session_factory, "--label-set-id", str(scope.id)) == 0
    assert len(table(session_factory, Document)) == 5


def test_cmu_bad_scope(dataset, session_factory, owner):
    for scope in ["0", "9999"]:
        assert run(dataset, session_factory, "--label-set-id", scope) == 2
    assert table(session_factory, Label) == []
    assert table(session_factory, Document) == []


def test_cmu_disabled_label_rolls_back(dataset, session_factory, owner):
    with session_factory() as db:
        db.add(Label(name="Comedy", is_active=False))
        db.commit()
    assert run(dataset, session_factory) == 2
    assert len(table(session_factory, Label)) == 1
    assert table(session_factory, Document) == []
