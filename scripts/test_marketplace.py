import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from package_skill import ROOT, build_marketplace
from quality34 import evaluate


class Marketplace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.docs = self.root / "input folder"
        self.docs.mkdir()
        archive = self.root / "draft.zip"
        digest = build_marketplace(archive)
        self.assertEqual(digest, build_marketplace(self.root / "repeat.zip"))
        self.script = self.root / "random temp name.py"
        with ZipFile(archive) as z:
            self.assertEqual(
                set(z.namelist()), {"doc-classifier/SKILL.md", "doc-classifier/scripts/preview.py"}
            )
            self.script.write_bytes(z.read("doc-classifier/scripts/preview.py"))

    def run_preview(self, *labels):
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(self.script),
                str(self.docs),
                *["--label=" + v for v in labels],
            ],
            cwd=self.root,
            capture_output=True,
            timeout=15,
        )

    def test_isolated(self):
        for src in (ROOT / "skills/doc-classifier/examples/inbox").glob("*.txt"):
            (self.docs / src.name).write_bytes(src.read_bytes())

        def snapshot():
            return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in self.docs.iterdir()}

        before = snapshot()
        r = self.run_preview("Học bổng", "Hợp đồng")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(before, snapshot())
        items = json.loads(r.stdout)["items"]
        self.assertEqual([i["suggestions"][0]["name"] for i in items], ["Hợp đồng", "Học bổng"])
        self.assertNotIn(str(self.docs), r.stdout.decode())

    def test_missing_readers_and_private_text(self):
        for name in ["a.pdf", "b.docx", "c.txt", ".ignored.txt"]:
            (self.docs / name).write_bytes(b"private_sample_123")
        r = self.run_preview("contract")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(b"private_sample_123", r.stdout + r.stderr)
        self.assertEqual(
            [i["status"] for i in json.loads(r.stdout)["items"]],
            ["missing_reader", "missing_reader", "no_match"],
        )

    def test_limits(self):
        self.assertEqual(self.run_preview("abc", "ABC").returncode, 2)
        for n in range(101):
            (self.docs / f"{n}.txt").touch()
        self.assertEqual(self.run_preview("abc").returncode, 2)

    def test_link(self):
        secret = self.root / "outside.txt"
        secret.write_text("secret")
        try:
            (self.docs / "alias.txt").symlink_to(secret)
        except OSError:
            self.skipTest("Cannot create symlink")
        r = self.run_preview("secret")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["items"][0]["status"], "skipped")

    def test_vietnamese_batch(self):
        metrics = evaluate(self.script)
        self.assertEqual(metrics["total"], 44)
        self.assertGreaterEqual(metrics["exact"], 40)
        self.assertEqual(metrics["false_alarms"], 0)
        self.assertEqual(evaluate(self.script, match="overlap")["exact"], 16)
        self.assertGreaterEqual(evaluate(self.script, match="overlap", broad=True)["hit"], 5)

    def test_single_word_accents(self):
        (self.docs / "test.txt").write_text("Bảo trì", encoding="utf-8")
        result = self.run_preview("Báo", "Bảo")
        hits = json.loads(result.stdout)["items"][0]["suggestions"]
        self.assertEqual([h["name"] for h in hits], ["Bảo"])

    def test_crlf_checkout(self):
        base = self.root / "marketplace/doc-classifier"
        for name in ("SKILL.md", "scripts/preview.py"):
            target = base / name
            target.parent.mkdir(exist_ok=True, parents=True)
            text = (ROOT / "marketplace/doc-classifier" / name).read_text(encoding="utf8")
            target.write_bytes(text.replace("\n", "\r\n").encode())
        self.assertEqual(
            build_marketplace(self.root / "win.zip", self.root),
            build_marketplace(self.root / "linux.zip"),
        )

    def test_alias_keeps_original_name(self):
        (self.docs / "file.txt").write_text("Tờ khai BHYT cho học sinh", encoding="utf8")
        command = [
            sys.executable,
            "-I",
            "-B",
            "-S",
            str(self.script),
            str(self.docs),
            "--label=Bảo hiểm",
            "--alias=Bảo hiểm=BHYT",
        ]
        result = subprocess.run(command, capture_output=True, check=True, timeout=15)
        row = json.loads(result.stdout)["items"][0]
        self.assertEqual([s["name"] for s in row["suggestions"]], ["Bảo hiểm"])
        self.assertNotIn("BHYT", str(row))
        for arg in ("--alias=Unknown=Xyz", "--match=semantic", "--e5-dir=."):
            invalid = subprocess.run([*command, arg], capture_output=True, timeout=15)
            self.assertEqual(invalid.returncode, 2)

    def test_invalid_model_fails_closed(self):
        folder = self.root / "model"
        folder.mkdir()
        (folder / "tokenizer.json").write_text("{}")
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(self.script),
                str(self.docs),
                "--match=semantic",
                "--label=Finance",
                "--e5-dir",
                str(folder),
            ],
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"verified local E5", result.stderr)
        self.assertFalse(result.stdout)

    def test_scores_and_model_identity(self):
        import runpy

        module = runpy.run_path(str(self.script))
        self.assertEqual(
            module["DIGESTS"], runpy.run_path(str(ROOT / "backend/app/services/e5.py"))["HASHES"]
        )
        select = module["select_semantic"]
        self.assertEqual(select(["X"], [0.839]), [])
        self.assertEqual(
            [h["name"] for h in select(list("abcde"), [0.86, 0.84, 0.857, 0.855, 0.854])],
            list("acd"),
        )
        with self.assertRaises(ValueError):
            select(["X"], [float("nan")])
