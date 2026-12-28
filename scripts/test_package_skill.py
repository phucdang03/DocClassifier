import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from package_skill import ASSETS, MODULES, ROOT, SKILL, build


class SkillArchive(unittest.TestCase):
    def test_repeatable_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            for base, names in ((Path("skills") / SKILL, ASSETS), (Path("backend/app"), MODULES)):
                for name in names:
                    dest = work / base / name
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    dest.write_bytes((ROOT / base / name).read_bytes())
            for name in (".env", "report.json", "malicious.py"):
                (work / "skills" / SKILL / name).write_text("private")
            one = work / "one.zip"
            self.assertEqual(build(one), build(work / "two.zip", work))
            with self.assertRaises(FileExistsError):
                build(one)
            with ZipFile(one) as z:
                self.assertIsNone(z.testzip())
                self.assertTrue(
                    z.read("doc-classifier/SKILL.md").startswith(b"---\nname: doc-classifier\n")
                )
                self.assertIn("doc-classifier/scripts/run.py", z.namelist())
                self.assertTrue(
                    all(n.startswith("doc-classifier/") and ".." not in n for n in z.namelist())
                )
                self.assertFalse(
                    any(n.endswith((".env", ".json", ".joblib", ".pyc")) for n in z.namelist())
                )
