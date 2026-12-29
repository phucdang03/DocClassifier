import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import review40
from release_candidate import package


def evidence(sha):
    score = dict(total=20, first=19, exact=16, empty=1, tp=27, fp=0, fn=5)
    return dict(
        commit=sha,
        retrieval=review40.EXPECTED,
        classification={k: dict(score) for k in ("lexical", "discovery", "lexical+history")},
    )


class ReadinessTest(unittest.TestCase):
    def test_candidate_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "candidate"
            package(root)
            manifest = json.loads((root / "manifest.json").read_text(encoding="ascii"))
            sha = manifest["commit"]
            report = review40.readiness(root, sha, evidence(sha))
            self.assertEqual(report["decision"], "HOLD")
            self.assertFalse(report["tag_authorized"])
            self.assertIn("uat", report["missing_or_failed"])
            with self.assertRaises(ValueError):
                review40.verify(root, "0" * 40)
            (root / "SHA256SUMS").write_text("bad", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "checksum"):
                review40.verify(root, sha)
            (root / manifest["archive"]).write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "manifest"):
                review40.verify(root, sha)

    @patch("review40.verify", return_value="abc")
    def test_missing_or_false_metrics(self, _verify):
        for metrics in [
            {},
            dict(review40.EXPECTED, extra=False),
            dict(review40.EXPECTED, grounded=11),
        ]:
            with self.assertRaises(ValueError):
                review40.readiness(None, "a" * 40, dict(evidence("a" * 40), retrieval=metrics))
        with self.assertRaisesRegex(ValueError, "different commit"):
            review40.readiness(None, "b" * 40, evidence("a" * 40))
        record = evidence("a" * 40)
        record["classification"]["lexical+history"]["exact"] = 14
        with self.assertRaisesRegex(ValueError, "regression"):
            review40.readiness(None, "a" * 40, record)

        record = evidence("a" * 40)
        record["classification"]["lexical"]["fp"] = 1
        with self.assertRaisesRegex(ValueError, "regression"):
            review40.readiness(None, "a" * 40, record)
