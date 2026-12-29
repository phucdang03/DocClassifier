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
