"""End-to-end repeated-event & failure-recovery test suite for SWYNEX Task 4.

Reuses Task 3's local mock_retry_dedup_server on 127.0.0.1 (sandbox only, zero real outreach).
Verifies:
  1. 24/24 practice records from Task 3 baseline route cleanly.
  2. Repeated-event stress test: replaying all 24 records produces 24/24 duplicate_skipped
     with 0 additional webhooks emitted.
  3. Failure & Runbook recovery test: persistent 503 exhausts MAX_RETRIES=3 -> dead_letters,
     then safe replay after recovery delivers once and caches idempotently.
  4. Normal, missing-input, and constraint-violation validation cases (T01-T06).
"""

from __future__ import annotations

import csv
import json
import pathlib
import sys
import urllib.error
import urllib.request
from typing import Any

DOC_DIR = pathlib.Path(__file__).resolve().parent
TASK4_DIR = DOC_DIR.parent
ROOT_DIR = TASK4_DIR.parent
TASK3_DOC = ROOT_DIR / "Task 3" / "DOCUMENTATION"

sys.path.insert(0, str(TASK3_DOC))
from mock_retry_dedup_server import MAX_RETRIES, start_server  # noqa: E402

TASK3_BASELINE = TASK3_DOC / "working-retry-dedup-output.csv"
TASK4_INPUT = TASK4_DIR / "PDATA" / "practice-data.csv"

OUTPUT_CSV = DOC_DIR / "working-test-recovery-output.csv"
LOG_JSON = DOC_DIR / "recovery-run-log.json"
VALIDATION_CSV = DOC_DIR / "validation-results.csv"


def post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> tuple[int, dict[str, Any]]:
    all_headers = {"Content-Type": "application/json"}
    if headers:
        all_headers.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=all_headers,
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
        assert base.startswith("http://127.0.0.1:"), "Must run strictly in local sandbox"
        h_code, h_body = get_json(f"{base}/health")
        assert h_code == 200 and h_body["status"] == "ok"

        baseline_by_event: dict[str, dict[str, str]] = {}
        if TASK3_BASELINE.exists():
            with open(TASK3_BASELINE, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    baseline_by_event[row["event_id"]] = row

        with open(TASK4_INPUT, newline="", encoding="utf-8") as f:
            input_rows = list(csv.DictReader(f))

        # Pass 1: Initial batch of 24 synthetic leads
        first_pass: list[dict[str, Any]] = []
        for row in input_rows:
            payload = {
                "event_id": row["event_id"],
                "lead_id": row["lead_id"],
                "segment": row["segment"],
                "status": row["status"],
                "attempt": int(row["attempt"]),
            }
            code, resp = post_json(f"{base}/api/leads/route", payload, headers={"Idempotency-Key": row["event_id"]})
            assert code == 200 and resp["dedup_status"] == "new"
            if row["event_id"] in baseline_by_event:
                assert resp["routing_state"] == baseline_by_event[row["event_id"]]["routing_state"]
                assert resp["assigned_owner"] == baseline_by_event[row["event_id"]]["assigned_owner"]
            first_pass.append(resp)

        # Pass 2: Full repeated-event replay (all 24 records)
        enriched_rows: list[dict[str, Any]] = []
        for row, r1 in zip(input_rows, first_pass):
            payload = {
                "event_id": row["event_id"],
                "lead_id": row["lead_id"],
                "segment": row["segment"],
                "status": row["status"],
                "attempt": int(row["attempt"]),
            }
            code2, r2 = post_json(f"{base}/api/leads/route", payload, headers={"Idempotency-Key": row["event_id"]})
            assert code2 == 200 and r2["dedup_status"] == "duplicate_skipped"
            enriched_rows.append(
                {
                    "event_id": row["event_id"],
                    "lead_id": row["lead_id"],
                    "segment": row["segment"],
                    "status": row["status"],
                    "attempt": row["attempt"],
                    "routing_state": r1["routing_state"],
                    "assigned_owner": r1["assigned_owner"],
                    "first_pass_dedup": r1["dedup_status"],
                    "repeat_pass_dedup": r2["dedup_status"],
                    "outreach_mode": "local_sandbox_no_real_outreach",
                }
            )

        _, mid_wh = get_json(f"{base}/webhooks/events")
        assert mid_wh["webhook_count"] == 24, f"Expected 24 webhooks after full replay, got {mid_wh['webhook_count']}"

        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(enriched_rows[0].keys()))
            writer.writeheader()
            writer.writerows(enriched_rows)

        # Validation Cases T01-T06 (including dead-letter & Runbook replay recovery)
        validation_rows: list[dict[str, str]] = []

        def record_test(tid: str, tcase: str, expected: str, observed: str, passed: bool, evidence: str) -> None:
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
            assert passed, f"{tid} failed: {observed}"

        # T01: Normal input
        c1, r1 = post_json(
            f"{base}/api/leads/route",
            {"event_id": "T4-NORM-001", "lead_id": "LEAD-T4-001", "segment": "Enterprise", "status": "open", "attempt": 1},
            headers={"Idempotency-Key": "T4-NORM-001"},
        )
        record_test(
            "T01",
            "Normal input - Enterprise open/1 (sandbox)",
            "HTTP 200, New Lead, dedup=new, delivered",
            f"HTTP {c1}, {r1['routing_state']}, dedup={r1['dedup_status']}, delivery={r1['delivery_status']}",
            c1 == 200 and r1["routing_state"] == "New Lead" and r1["delivery_status"] == "delivered",
            f"key=T4-NORM-001 -> HTTP {c1}, owner={r1['assigned_owner']}, sandbox={base}",
        )

        # T02: Missing input
        c2, r2 = post_json(
            f"{base}/api/leads/route",
            {"event_id": "T4-MISS-002", "lead_id": "LEAD-T4-002", "segment": "", "status": "open", "attempt": 1},
        )
        record_test(
            "T02",
            "Missing or empty input - blank segment",
            "HTTP 422, Manual Review, retries=0",
            f"HTTP {c2}, {r2['routing_state']}, retries={r2['retry_attempts']}",
            c2 == 422 and r2["routing_state"] == "Manual Review" and r2["retry_attempts"] == 0,
            f"key=T4-MISS-002 -> HTTP {c2}, state={r2['routing_state']}, not_dispatched",
        )

        # T03: Constraint violation
        c3, r3 = post_json(
            f"{base}/api/leads/route",
            {"event_id": "T4-CONSTR-003", "lead_id": "LEAD-T4-003", "segment": "Small business", "status": "pending", "attempt": 4},
        )
        record_test(
            "T03",
            "Constraint violation - attempt=4 (> max 3)",
            "HTTP 400, Validation Failed, retries=0",
            f"HTTP {c3}, {r3['routing_state']}, retries={r3['retry_attempts']}",
            c3 == 400 and r3["routing_state"] == "Validation Failed" and r3["retry_attempts"] == 0,
            f"key=T4-CONSTR-003 -> HTTP {c3}, state={r3['routing_state']}, not_dispatched",
        )

        # T04: Repeated batch idempotency (24/24 replayed)
        record_test(
            "T04",
            "Repeated events - replay all 24 practice leads",
            "24/24 duplicate_skipped, webhook_count=24",
            f"24/24 duplicate_skipped, webhook_count={mid_wh['webhook_count']}",
            mid_wh["webhook_count"] == 24,
            "All 24 events replayed with Idempotency-Key -> 0 extra webhooks emitted",
        )

        # T05: Failure capture (5 transient 503s -> dead_letters)
        fail_payload = {"event_id": "T4-REC-005", "lead_id": "LEAD-T4-005", "segment": "Mid-market", "status": "pending", "attempt": 2}
        c5, r5 = post_json(
            f"{base}/api/leads/route",
            fail_payload,
            headers={"Idempotency-Key": "T4-REC-005", "X-Simulate-Transient-Failures": "5"},
        )
        _, wh_after_fail = get_json(f"{base}/webhooks/events")
        record_test(
            "T05",
            "Failure handling - 5x 503 exhausts retries into dead_letters",
            f"HTTP 502, retries={MAX_RETRIES}, dead_letter_count=1",
            f"HTTP {c5}, retries={r5['retry_attempts']}, dead_letter_count={wh_after_fail['dead_letter_count']}",
            c5 == 502 and r5["retry_attempts"] == MAX_RETRIES and wh_after_fail["dead_letter_count"] == 1,
            f"key=T4-REC-005 -> HTTP {c5}, delivery={r5['delivery_status']}, not cached",
        )

        # T06: Runbook failure recovery (replay dead-lettered event once healthy, then verify dedup)
        c6a, r6a = post_json(f"{base}/api/leads/route", fail_payload, headers={"Idempotency-Key": "T4-REC-005"})
        c6b, r6b = post_json(f"{base}/api/leads/route", fail_payload, headers={"Idempotency-Key": "T4-REC-005"})
        record_test(
            "T06",
            "Failure recovery - Runbook replay of dead-lettered event + re-dedup",
            "Replay 1: HTTP 200 delivered/recovered; Replay 2: duplicate_skipped",
            f"Replay 1: HTTP {c6a} {r6a['delivery_status']} (retries={r6a['retry_attempts']}); Replay 2: {r6b['dedup_status']}",
            c6a == 200 and r6a["delivery_status"] in ("delivered", "delivered_after_retry") and c6b == 200 and r6b["dedup_status"] == "duplicate_skipped",
            "Dead-lettered T4-REC-005 recovered cleanly on replay (clearing remaining 2 transient 503s) and was then cached idempotently",
        )

        with open(VALIDATION_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
            )
            writer.writeheader()
            writer.writerows(validation_rows)

        _, final_wh = get_json(f"{base}/webhooks/events")
        LOG_JSON.write_text(
            json.dumps(
                {
                    "outreach_mode": "local_sandbox_no_real_outreach",
                    "practice_records_tested": len(enriched_rows),
                    "repeated_events_skipped": len(enriched_rows),
                    "validation_cases_passed": len(validation_rows),
                    "total_webhooks_delivered": final_wh["webhook_count"],
                    "idempotency_keys_cached": final_wh["idempotency_keys_cached"],
                    "dead_letters_captured": final_wh["dead_letter_count"],
                    "dead_letter_recovery_verified": True,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(
            f"SUCCESS: {len(enriched_rows)}/24 routed + 24/24 repeat-skipped + "
            f"{len(validation_rows)}/6 validation & recovery cases passed."
        )
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
