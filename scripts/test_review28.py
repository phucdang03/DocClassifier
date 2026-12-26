import unittest

import pilot
from review28 import review

SHA = "a" * 40


class ReviewTest(unittest.TestCase):
    def setUp(self):
        people = [[str(i), "1", "1", "1", "1", "0"] for i in range(5)]
        people[0][-2:] = ["0", "2"]
        files = [[str(i), "1", "txt", "a", "a", "", "", ""] for i in range(30)]
        files[0][2:] = ["scan", "a", "", "", "", "ocr"]
        self.trial = pilot.score(people, files)
        self.record = dict(
            sha=SHA,
            ci_passed=True,
            independent_sessions=True,
            files_reviewed=True,
            host="test.invalid",
            dns_proxy_checked=True,
            isolation_verified=True,
            representative_load=True,
            p95_limit_ms=dict(ready=3, library=5),
            backup_verified=True,
            clean_restore=True,
            originals_labels_predictions=True,
            revocations_reconciled=True,
            restore_seconds=10,
            rto_seconds=10,
            data_loss_seconds=0,
            rpo_seconds=1,
            cost_usd=0,
            budget_usd=0,
            retention_days=7,
            retention_approved=True,
            retention_owner_assigned=True,
            independent_demo=True,
        )
        self.probe = dict(
            scope="target",
            host="test.invalid",
            https=True,
            health="ok",
            ready="ready",
            user_denied_admin=True,
            session_revoked=True,
            load={k: dict(p95_ms=3, requests=100) for k in ["ready", "library"]},
        )

    def test_anonymous(self):
        self.assertEqual(self.trial["completed"], 4)
        self.assertEqual(self.trial["help_events"], 2)
        self.assertEqual(self.trial["errors_by_kind"], {"scan": {"ocr": 1}})
        self.assertNotIn("person", str(self.trial))
        result = review(SHA, self.record, self.probe, self.trial)
        self.assertEqual(result["decision"], "REQUIRES_OWNER_REVIEW")
        self.assertFalse(result["tag_authorized"])

    def test_hold(self):
        self.assertEqual(review(SHA, {}, {}, None)["decision"], "HOLD")
        for field in self.record:
            record = self.record.copy()
            del record[field]
            self.assertEqual(review(SHA, record, self.probe, self.trial)["decision"], "HOLD", field)
        for patch in [
            dict(scope="local"),
            dict(user_denied_admin=False),
            dict(https=False),
            dict(host="other.invalid"),
        ]:
            self.assertEqual(
                review(SHA, self.record, self.probe | patch, self.trial)["decision"], "HOLD"
            )
        for patch in [
            dict(sha="b" * 40),
            dict(cost_usd=1),
            dict(restore_seconds=11),
            dict(data_loss_seconds=2),
            dict(retention_days=True),
            dict(p95_limit_ms=dict(ready=1, library=2)),
        ]:
            self.assertEqual(
                review(SHA, self.record | patch, self.probe, self.trial)["decision"], "HOLD"
            )
        self.assertEqual(
            review(
                SHA, self.record, self.probe, self.trial | dict(completed=3, meets_task_goal=False)
            )["decision"],
            "HOLD",
        )

    def test_assistance(self):
        for visits in ("-1", "abc", "1"):
            with self.assertRaises(ValueError):
                pilot.score([["p", "1", "1", "1", "1", visits]] * 5, [[]] * 30)
