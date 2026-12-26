import unittest

from release_candidate import validate


class CandidateTests(unittest.TestCase):
    files = {
        "README.md",
        "CHANGELOG.md",
        "compose.production.yml",
        "backend/alembic/versions/0011_account_security.py",
        "backend/alembic/versions/0012_privacy.py",
        "backend/alembic/versions/0013_contributions.py",
        "backend/alembic/versions/0014_personal_sets.py",
        "backend/alembic/versions/0015_library.py",
        "backend/alembic/versions/0016_lifecycle.py",
        "backend/alembic/versions/0017_jobs.py",
        "backend/alembic/versions/0018_analysis.py",
        "backend/alembic/versions/0019_chunks.py",
        "backend/alembic/versions/0020_plans.py",
        "frontend/package-lock.json",
    }

    def test_template(self):
        validate(self.files | {".env.example", "backend/storage/.gitkeep"})

    def test_missing_migration(self):
        with self.assertRaises(ValueError):
            validate({f for f in self.files if not f.endswith(".py")})

    def test_runtime_files(self):
        for name in (
            "backend/.env",
            ".env.production",
            "x.dump",
            "server.key",
            "model.joblib",
            "backend/storage/file.txt",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate(self.files | {name})
