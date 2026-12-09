"""End-to-end runner for SWYNEX Task 2 (Connect mock APIs and webhooks).

1. Starts the local mock API + webhook server.
2. Reads the Task 1 baseline output (or Task 2 practice-data.csv fallback).
3. Sends all 24 synthetic records to POST /api/leads/route, verifying Task 1 parity
   and live local webhook delivery to POST /webhooks/lead-routed.
4. Executes 6 validation test cases (normal, missing input, constraint violations)
   and writes working-integration-output.csv, webhook-log.json, and validation-results.csv.
"""

from __future__ import annotations

import csv
import json
import pathlib
import urllib.error
import urllib.request
from typing import Any

from mock_api_webhook_server import start_server

DOC_DIR = pathlib.Path(__file__).resolve().parent
TASK2_DIR = DOC_DIR.parent
ROOT_DIR = TASK2_DIR.parent

TASK1_BASELINE = ROOT_DIR / "Task 1" / "DOCUMENTATION" / "working-practice-data.csv"
TASK2_INPUT = TASK2_DIR / "PDATA" / "practice-data.csv"

OUTPUT_CSV = DOC_DIR / "working-integration-output.csv"
WEBHOOK_LOG = DOC_DIR / "webhook-log.json"
VALIDATION_CSV = DOC_DIR / "validation-results.csv"


def post_json(url: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def get_json(url: str) -> tuple[int, dict[str, Any]]:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main() -> None:
    server, state, _ = start_server(host="127.0.0.1", port=0)
    base = state.base_url
    try:
        health_code, health_body = get_json(f"{base}/health")
        assert health_code == 200 and health_body["status"] == "ok"

        # Begin from preceding Task 1 output when available; fall back to Task 2 PDATA.
        baseline_by_event: dict[str, dict[str, str]] = {}
        if TASK1_BASELINE.exists():
            with open(TASK1_BASELINE, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    baseline_by_event[row["event_id"]] = row

        with open(TASK2_INPUT, newline="", encoding="utf-8") as f:
            input_rows = list(csv.DictReader(f))

        enriched_rows: list[dict[str, Any]] = []
        for row in input_rows:
            payload = {
                "event_id": row["event_id"],
                "lead_id": row["lead_id"],
                "segment": row["segment"],
                "status": row["status"],
                "attempt": int(row["attempt"]),
            }
            code, resp = post_json(f"{base}/api/leads/route", payload)
            assert code == 200, f"Unexpected HTTP {code} for {row['event_id']}: {resp}"
            assert resp["webhook_status"] == "delivered", f"Webhook failed for {row['event_id']}"

            if row["event_id"] in baseline_by_event:
                base_row = baseline_by_event[row["event_id"]]
                assert resp["routing_state"] == base_row["routing_state"]
                assert resp["assigned_owner"] == base_row["assigned_owner"]
                assert str(resp["escalation_flag"]) == base_row["escalation_flag"]

            enriched_rows.append(
                {
                    "event_id": row["event_id"],
                    "lead_id": row["lead_id"],
                    "segment": row["segment"],
                    "status": row["status"],
                    "attempt": row["attempt"],
                    "routing_state": resp["routing_state"],
                    "assigned_owner": resp["assigned_owner"],
                    "escalation_flag": resp["escalation_flag"],
                    "api_status_code": code,
                    "webhook_status": resp["webhook_status"],
                    "webhook_id": resp["webhook_id"],
                }
            )

        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(enriched_rows[0].keys()))
            writer.writeheader()
            writer.writerows(enriched_rows)

        wh_code, wh_body = get_json(f"{base}/webhooks/events")
        assert wh_code == 200 and wh_body["count"] == len(input_rows)
        WEBHOOK_LOG.write_text(json.dumps(wh_body, indent=2), encoding="utf-8")

        # Run 6 validation cases against the live mock endpoints
        tests = [
            (
                "T01",
                "Normal input - Enterprise open/1 via POST /api/leads/route",
                "HTTP 200, New Lead, Enterprise Account Executive, webhook delivered",
                {"event_id": "EVENT-0003", "lead_id": "LEAD-0003", "segment": "Enterprise", "status": "open", "attempt": 1},
                lambda c, r: c == 200 and r["routing_state"] == "New Lead" and r["webhook_status"] == "delivered",
            ),
            (
                "T02",
                "Missing or empty input - blank segment",
                "HTTP 422, Manual Review, webhook not_dispatched",
                {"event_id": "TEST-002", "lead_id": "LEAD-TEST-002", "segment": "", "status": "open", "attempt": 1},
                lambda c, r: c == 422 and r["routing_state"] == "Manual Review" and r["webhook_status"] == "not_dispatched",
            ),
            (
                "T03",
                "Constraint violation - attempt=4 (exceeds max 3)",
                "HTTP 400, Validation Failed, webhook not_dispatched",
                {"event_id": "TEST-003", "lead_id": "LEAD-TEST-003", "segment": "Small business", "status": "pending", "attempt": 4},
                lambda c, r: c == 400 and r["routing_state"] == "Validation Failed" and r["webhook_status"] == "not_dispatched",
            ),
            (
                "T04",
                "Normal input - Mid-market pending/2 via POST /api/leads/route",
                "HTTP 200, In Progress, Mid-market Account Executive, webhook delivered",
                {"event_id": "EVENT-0018", "lead_id": "LEAD-0018", "segment": "Mid-market", "status": "pending", "attempt": 2},
                lambda c, r: c == 200 and r["routing_state"] == "In Progress" and r["webhook_status"] == "delivered",
            ),
            (
                "T05",
                "Normal input - Small business closed/1 via POST /api/leads/route",
                "HTTP 200, Closed, SMB Sales Team, webhook delivered",
                {"event_id": "EVENT-0001", "lead_id": "LEAD-0001", "segment": "Small business", "status": "closed", "attempt": 1},
                lambda c, r: c == 200 and r["routing_state"] == "Closed" and r["webhook_status"] == "delivered",
            ),
            (
                "T06",
                "Constraint violation - invalid status 'unknown'",
                "HTTP 400, Validation Failed, webhook not_dispatched",
                {"event_id": "TEST-006", "lead_id": "LEAD-TEST-006", "segment": "Mid-market", "status": "unknown", "attempt": 2},
                lambda c, r: c == 400 and r["routing_state"] == "Validation Failed" and r["webhook_status"] == "not_dispatched",
            ),
        ]

        validation_rows: list[dict[str, str]] = []
        for tid, tcase, expected, req_body, check in tests:
            code, resp = post_json(f"{base}/api/leads/route", req_body)
            passed = check(code, resp)
            observed = f"HTTP {code}, {resp['routing_state']}, {resp.get('assigned_owner', 'Unassigned')}, webhook {resp['webhook_status']}"
            evidence = f"POST /api/leads/route payload={json.dumps(req_body)} -> status={code}, state={resp['routing_state']}, webhook={resp['webhook_status']}"
            validation_rows.append(
                {
                    "test_id": tid,
                    "test_case": tcase,
                    "expected": expected,
                    "observed": observed,
                    "pass_fail": "Pass" if passed else "Fail",
                    "evidence": evidence,
                }
            )
            assert passed, f"Validation case {tid} failed: {observed}"

        with open(VALIDATION_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
            )
            writer.writeheader()
            writer.writerows(validation_rows)

        print(f"SUCCESS: {len(enriched_rows)}/24 records routed + {wh_body['count']} webhooks delivered + {len(validation_rows)}/6 validation cases passed.")
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
