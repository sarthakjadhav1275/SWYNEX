"""End-to-end runner for SWYNEX Task 3 (Add retries and deduplication).

1. Starts the local retry + idempotency mock server.
2. Reads Task 2's working-integration-output.csv baseline (or Task 3 PDATA/practice-data.csv).
3. Routes all 24 records using event_id as the Idempotency-Key, then replays 5 duplicate
   events to verify zero duplicate webhooks are emitted.
4. Executes 6 validation cases (normal, missing input, constraint violation,
   deduplication, bounded retry recovery, and retry exhaustion/dead-letter).
5. Writes working-retry-dedup-output.csv, dedup-and-retry-log.json, and validation-results.csv.
"""

from __future__ import annotations

import csv
import json
import pathlib
import urllib.error
import urllib.request
from typing import Any

from mock_retry_dedup_server import MAX_RETRIES, start_server

DOC_DIR = pathlib.Path(__file__).resolve().parent
TASK3_DIR = DOC_DIR.parent
ROOT_DIR = TASK3_DIR.parent

TASK2_BASELINE = ROOT_DIR / "Task 2" / "DOCUMENTATION" / "working-integration-output.csv"
TASK3_INPUT = TASK3_DIR / "PDATA" / "practice-data.csv"

OUTPUT_CSV = DOC_DIR / "working-retry-dedup-output.csv"
LOG_JSON = DOC_DIR / "dedup-and-retry-log.json"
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
        h_code, h_body = get_json(f"{base}/health")
        assert h_code == 200 and h_body["status"] == "ok"

        baseline_by_event: dict[str, dict[str, str]] = {}
        if TASK2_BASELINE.exists():
            with open(TASK2_BASELINE, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    baseline_by_event[row["event_id"]] = row

        with open(TASK3_INPUT, newline="", encoding="utf-8") as f:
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
            code, resp = post_json(
                f"{base}/api/leads/route",
                payload,
                headers={"Idempotency-Key": row["event_id"]},
            )
            assert code == 200 and resp["dedup_status"] == "new"
            assert resp["delivery_status"] == "delivered"

            if row["event_id"] in baseline_by_event:
                b = baseline_by_event[row["event_id"]]
                assert resp["routing_state"] == b["routing_state"]
                assert resp["assigned_owner"] == b["assigned_owner"]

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
                    "idempotency_key": resp["idempotency_key"],
                    "dedup_status": resp["dedup_status"],
                    "retry_attempts": resp["retry_attempts"],
                    "delivery_status": resp["delivery_status"],
                }
            )

        # Replay first 5 events to verify idempotent deduplication
        replay_results = []
        for row in input_rows[:5]:
            payload = {
                "event_id": row["event_id"],
                "lead_id": row["lead_id"],
                "segment": row["segment"],
                "status": row["status"],
                "attempt": int(row["attempt"]),
            }
            code, resp = post_json(
                f"{base}/api/leads/route",
                payload,
                headers={"Idempotency-Key": row["event_id"]},
            )
            assert code == 200 and resp["dedup_status"] == "duplicate_skipped"
            replay_results.append({"event_id": row["event_id"], "dedup_status": resp["dedup_status"]})

        _, mid_events = get_json(f"{base}/webhooks/events")
        assert mid_events["webhook_count"] == 24, f"Expected 24 webhooks after replay, got {mid_events['webhook_count']}"

        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(enriched_rows[0].keys()))
            writer.writeheader()
            writer.writerows(enriched_rows)

        # Run 6 validation cases (Normal, Missing, Constraint, Dedup, Retry Recovery, Retry Exhaustion)
        tests = [
            (
                "T01",
                "Normal input - Enterprise open/1 (new event)",
                "HTTP 200, New Lead, dedup_status=new, retry_attempts=1, delivered",
                {"event_id": "TEST-NEW-001", "lead_id": "LEAD-TEST-001", "segment": "Enterprise", "status": "open", "attempt": 1},
                {"Idempotency-Key": "TEST-NEW-001"},
                lambda c, r: c == 200 and r["routing_state"] == "New Lead" and r["dedup_status"] == "new" and r["retry_attempts"] == 1,
            ),
            (
                "T02",
                "Missing or empty input - blank segment (non-retryable)",
                "HTTP 422, Manual Review, retry_attempts=0, not_dispatched",
                {"event_id": "TEST-MISS-002", "lead_id": "LEAD-TEST-002", "segment": "", "status": "open", "attempt": 1},
                {},
                lambda c, r: c == 422 and r["routing_state"] == "Manual Review" and r["retry_attempts"] == 0,
            ),
            (
                "T03",
                "Constraint violation - attempt=4 (non-retryable)",
                "HTTP 400, Validation Failed, retry_attempts=0, not_dispatched",
                {"event_id": "TEST-CONSTR-003", "lead_id": "LEAD-TEST-003", "segment": "Small business", "status": "pending", "attempt": 4},
                {},
                lambda c, r: c == 400 and r["routing_state"] == "Validation Failed" and r["retry_attempts"] == 0,
            ),
            (
                "T04",
                "Deduplication - replay EVENT-0003 with same Idempotency-Key",
                "HTTP 200, dedup_status=duplicate_skipped, no new webhook",
                {"event_id": "EVENT-0003", "lead_id": "LEAD-0003", "segment": "Enterprise", "status": "open", "attempt": 1},
                {"Idempotency-Key": "EVENT-0003"},
                lambda c, r: c == 200 and r["dedup_status"] == "duplicate_skipped" and r["routing_state"] == "New Lead",
            ),
            (
                "T05",
                "Bounded retry recovery - 2 transient 503s then success on 3rd attempt",
                f"HTTP 200, retry_attempts=3 (<= {MAX_RETRIES}), delivered_after_retry",
                {"event_id": "TEST-RETRY-OK-005", "lead_id": "LEAD-TEST-005", "segment": "Mid-market", "status": "pending", "attempt": 2},
                {"Idempotency-Key": "TEST-RETRY-OK-005", "X-Simulate-Transient-Failures": "2"},
                lambda c, r: c == 200 and r["retry_attempts"] == 3 and r["delivery_status"] == "delivered_after_retry",
            ),
            (
                "T06",
                "Bounded retry exhaustion - 5 transient 503s stops at MAX_RETRIES=3",
                f"HTTP 502, retry_attempts={MAX_RETRIES}, retry_exhausted_dead_letter",
                {"event_id": "TEST-RETRY-FAIL-006", "lead_id": "LEAD-TEST-006", "segment": "Small business", "status": "closed", "attempt": 1},
                {"Idempotency-Key": "TEST-RETRY-FAIL-006", "X-Simulate-Transient-Failures": "5"},
                lambda c, r: c == 502 and r["retry_attempts"] == MAX_RETRIES and r["delivery_status"] == "retry_exhausted_dead_letter",
            ),
        ]

        validation_rows: list[dict[str, str]] = []
        for tid, tcase, expected, req_body, hdrs, check in tests:
            code, resp = post_json(f"{base}/api/leads/route", req_body, headers=hdrs)
            passed = check(code, resp)
            observed = (
                f"HTTP {code}, {resp['routing_state']}, dedup={resp['dedup_status']}, "
                f"retries={resp['retry_attempts']}, delivery={resp['delivery_status']}"
            )
            evidence = (
                f"POST /api/leads/route key={hdrs.get('Idempotency-Key', req_body['event_id'])} -> "
                f"status={code}, dedup={resp['dedup_status']}, attempts={resp['retry_attempts']}, delivery={resp['delivery_status']}"
            )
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
            assert passed, f"Validation {tid} failed: {observed}"

        with open(VALIDATION_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
            )
            writer.writeheader()
            writer.writerows(validation_rows)

        _, final_events = get_json(f"{base}/webhooks/events")
        LOG_JSON.write_text(
            json.dumps(
                {
                    "max_retries": MAX_RETRIES,
                    "practice_records_routed": len(enriched_rows),
                    "replay_dedup_checks": replay_results,
                    "webhook_count_total": final_events["webhook_count"],
                    "idempotency_keys_cached": final_events["idempotency_keys_cached"],
                    "dead_letter_count": final_events["dead_letter_count"],
                    "dead_letters": final_events["dead_letters"],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(
            f"SUCCESS: {len(enriched_rows)}/24 routed + {len(replay_results)}/5 duplicates skipped + "
            f"{len(validation_rows)}/6 validation cases passed (dead_letters={final_events['dead_letter_count']})."
        )
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
