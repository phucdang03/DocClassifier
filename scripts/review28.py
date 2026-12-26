"""Offline evidence review, never a deployment or a release authorization."""

import argparse
import json
import math
import re
from pathlib import Path

import pilot


def number(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def review(sha, record, probe, trial):
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Expected full commit SHA")
    checks = {}
    checks["same_candidate"] = record.get("sha") == sha and record.get("ci_passed") is True
    checks["uat"] = bool(
        trial
        and trial["meets_task_goal"]
        and trial["help_events"] is not None
        and record.get("independent_sessions") is True
        and record.get("files_reviewed") is True
    )
    checks["target"] = (
        probe.get("scope") == "target"
        and isinstance(probe.get("host"), str)
        and probe["host"].strip().lower().rstrip(".") not in ("", "localhost", "127.0.0.1", "::1")
        and probe.get("host") == record.get("host")
        and record.get("dns_proxy_checked") is True
        and probe.get("https") is True
        and probe.get("ready") == "ready"
        and probe.get("health") == "ok"
    )
    checks["permissions"] = (
        probe.get("user_denied_admin") is True
        and probe.get("session_revoked") is True
        and record.get("isolation_verified") is True
    )

    def latency(route):
        item = probe.get("load", {}).get(route, {})
        actual = item.get("p95_ms")
        limit = record.get("p95_limit_ms", {}).get(route)
        return (
            number(actual)
            and number(limit)
            and 0 < limit
            and actual <= limit
            and type(item.get("requests")) is int
            and item["requests"] > 0
        )

    checks["target_load"] = record.get("representative_load") is True and all(
        latency(r) for r in ("ready", "library")
    )
    checks["restore"] = all(
        record.get(k) is True
        for k in (
            "backup_verified",
            "clean_restore",
            "originals_labels_predictions",
            "revocations_reconciled",
        )
    )
    for metric, limit in [
        ("restore_seconds", "rto_seconds"),
        ("data_loss_seconds", "rpo_seconds"),
        ("cost_usd", "budget_usd"),
    ]:
        checks[metric] = (
            number(record.get(metric))
            and number(record.get(limit))
            and record[metric] <= record[limit]
        )
    checks["retention"] = (
        record.get("retention_approved") is True
        and record.get("retention_owner_assigned") is True
        and type(record.get("retention_days")) is int
        and record["retention_days"] >= 0
    )
    checks["independent_demo"] = record.get("independent_demo") is True
    missing = [k for k, v in checks.items() if not v]
    return {
        "candidate": sha,
        "decision": "HOLD" if missing else "REQUIRES_OWNER_REVIEW",
        "tag_authorized": False,
        "missing_or_failed": missing,
        "anonymous_trial": trial,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha")
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    record, probe, trial = {}, {}, None
    if root := args.evidence:

        def load(name):
            path = root / name
            return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}

        record = load("review.json")
        probe = load("target.json")
        if (root / "people.csv").exists() and (root / "files.csv").exists():
            trial = pilot.score(
                pilot.rows(root / "people.csv", pilot.PERSON),
                pilot.rows(root / "files.csv", pilot.FILE),
            )
    result = review(args.sha, record, probe, trial)
    print(json.dumps(result, indent=2))
    return int(bool(result["missing_or_failed"]))


if __name__ == "__main__":
    raise SystemExit(main())
