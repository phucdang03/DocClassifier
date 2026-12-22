import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import acceptance
import pilot


class AcceptanceTests(unittest.TestCase):
    def test_cookie(self):
        base = "dc_refresh_123=value; Path=/api/auth/refresh; Secure; HttpOnly; SameSite=strict"
        self.assertEqual(
            acceptance.refresh_cookie({"Set-Cookie": base}, "123"), "dc_refresh_123=value"
        )
        for item in ["Secure", "HttpOnly", "SameSite=strict", "/api/auth/refresh"]:
            with self.assertRaises(RuntimeError):
                acceptance.refresh_cookie({"Set-Cookie": base.replace(item, "")}, "123")

    @patch(
        "acceptance.time.perf_counter", side_effect=[x for i in range(1, 21) for x in (0, i / 1000)]
    )
    def test_percentile(self, clock):
        self.assertEqual(acceptance.measure(lambda: None, 1, 20)["p95_ms"], 19)

    def test_stop_on_error(self):
        with self.assertRaises(RuntimeError):
            acceptance.measure(lambda: acceptance.require(False, "failed"), 1, 2)

    def test_trial(self):
        people = [[str(i), "1", "1", "1", "1"] for i in range(5)]
        files = [[str(i), "1", "pdf", "A|B", "C", "D", "B", ""] for i in range(30)]
        people[0][-1] = "0"
        files[0][4:] = ["", "", "", "ocr"]
        files[1][4:] = ["", "", "", ""]
        files[2][4:] = ["C", "", "", ""]
        report = pilot.score(people, files)
        self.assertTrue(report["meets_task_goal"])
        self.assertEqual(report["outcomes"], dict(hit3=27, empty=1, miss=1, error=1))
        people[1][2] = "0"
        self.assertFalse(pilot.score(people, files)["meets_task_goal"])
        with self.assertRaises(ValueError):
            pilot.score(people, files[:29])
        files[3][1] = "0"
        with self.assertRaises(ValueError):
            pilot.score(people, files)

    def test_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "trial.csv"
            path.write_text(pilot.PERSON + "\nA,1,1,1,1\na,1,1,1,1\n")
            with self.assertRaises(ValueError):
                pilot.rows(path, pilot.PERSON)
