import json
import subprocess
import sys
from pathlib import Path

import pytest
from sklearn.feature_extraction.text import TfidfVectorizer

from app.docclassifier_core.inference import InvalidProbability, classify_text
from app.docclassifier_core.planning import preview_changes


@pytest.fixture
def bundle():
    return dict(
        vectorizer=TfidfVectorizer().fit(["hợp đồng"]),
        threshold=0.5,
        estimators=[0.5, 0.5, 0.1],
        label_ids=[3, 2, 1],
        names={3: "Nhà ở", 2: "Hợp đồng", 1: "Khác"},
    )


def test_multilabel_preview(bundle):
    result = classify_text(bundle, "hợp đồng")
    names = [s["name"] for s in result["scores"] if s["selected"]]
    assert names == ["Hợp đồng", "Nhà ở"]
    original = ["Cá nhân"]
    plan = preview_changes(original, None, matches=True, targets=names + names, folder="Thuê")
    assert plan["before"] == {"labels": ["Cá nhân"], "folder": None}
    assert plan["after"] == {"labels": ["Cá nhân", *names], "folder": "Thuê"}
    assert plan["actions"] == ["assign_labels", "move_document"]
    assert original == ["Cá nhân"]
    json.dumps(plan)


@pytest.mark.parametrize(
    "matches,targets,state", [(False, ["B"], "clarify"), (True, ["A"], "skip"), (True, [], "read")]
)
def test_no_change(matches, targets, state):
    plan = preview_changes(["A"], "Home", matches=matches, targets=targets)
    assert plan["state"] == state
    assert plan["actions"] == []
    assert plan["before"] == plan["after"]


def test_empty_and_unknown(bundle):
    with pytest.raises(ValueError):
        classify_text(bundle, "  ")
    assert classify_text(bundle, "xyz") == dict(no_features=True, scores=[])


@pytest.mark.parametrize("value", [float("nan"), -0.1, 1.1])
def test_bad_probability(bundle, value):
    bundle["estimators"][0] = value
    with pytest.raises(InvalidProbability):
        classify_text(bundle, "hợp đồng")


def test_standalone():
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            """
import sys
sys.path.insert(0,sys.argv[1])
from docclassifier_core.inference import classify_text
from docclassifier_core.planning import preview_changes
assert not {"fastapi","sqlalchemy","app"} & sys.modules.keys()
assert preview_changes([],None,matches=True)["state"] == "read"
""",
            str(Path(__file__).resolve().parents[1] / "app"),
        ],
        check=True,
    )
