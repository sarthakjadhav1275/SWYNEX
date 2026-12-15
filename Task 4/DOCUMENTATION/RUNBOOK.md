# Operational Runbook — Simulated Lead Routing Workflow

**System:** SWYNEX Lead Routing Pipeline (Tasks 1–4)  
**Environment:** Local `127.0.0.1` Sandbox (`outreach_mode = local_sandbox_no_real_outreach`)  
**Dependencies:** Python 3.10+ (standard library only; zero external APIs or real outreach)

---

## 1. Purpose & Sandbox Guardrails
This Runbook documents how to operate, test, and recover the simulated Lead Routing workflow safely without triggering real customer outreach or touching production CRM accounts.

- **No Real Outreach:** All HTTP calls (`POST /api/leads/route`, `POST /webhooks/lead-routed`) run strictly against `127.0.0.1`.
- **No Silent Data Mutation:** Missing fields are never auto-filled; they route explicitly to `Manual Review`.
- **Synthetic Data Only:** All `EVENT-*`, `LEAD-*`, and `T4-*` identifiers are fictional.

---

## 2. Pre-Flight & Reproduction Commands

Run the full automated verification suite (repeated events + failure recovery):
```bash
python "Task 4/DOCUMENTATION/test_workflow_recovery.py"
```
Expected output:
```text
SUCCESS: 24/24 routed + 24/24 repeat-skipped + 6/6 validation & recovery cases passed.
```

To inspect live server health when running standalone (`python "Task 3/DOCUMENTATION/mock_retry_dedup_server.py"`):
```bash
curl http://127.0.0.1:8788/health
curl http://127.0.0.1:8788/webhooks/events
```

---

## 3. Incident & Recovery Playbooks

### Playbook A — `HTTP 422` (`Manual Review` / Missing Input)
- **Trigger:** One or more required fields (`event_id`, `lead_id`, `segment`, `status`, `attempt`) are missing or blank.
- **Behavior:** Fails fast (`retry_attempts = 0`), does **not** dispatch a webhook, and is **not** cached.
- **Operator Action:** Inspect the source payload, supply the missing field from the upstream form/CRM export, and resubmit with the original `event_id`.

### Playbook B — `HTTP 400` (`Validation Failed` / Constraint Violation)
- **Trigger:** `segment` not in `{"Enterprise", "Mid-market", "Small business"}`, `status` not in `{"open", "pending", "closed"}`, or `attempt` not an integer in `1..3`.
- **Behavior:** Fails fast (`retry_attempts = 0`), no webhook dispatched, not cached.
- **Operator Action:** Correct the invalid field value at the source and re-submit.

### Playbook C — `HTTP 200` with `dedup_status = "duplicate_skipped"` (Repeated Event)
- **Trigger:** An upstream retry or duplicate batch re-sends an `event_id` that was already delivered.
- **Behavior:** Returns the cached `200` routing decision immediately; **zero** duplicate webhooks are emitted.
- **Operator Action:** No action needed. Confirm `GET /webhooks/events` shows `webhook_count` unchanged.

### Playbook D — `HTTP 502` (`retry_exhausted_dead_letter`) & Safe Replay Recovery
- **Trigger:** Downstream webhook returns `5xx` or times out across all `MAX_RETRIES = 3` attempts.
- **Behavior:** Server stops retrying, returns `HTTP 502`, appends the event to `dead_letters`, and **does not cache** the `Idempotency-Key` so recovery remains possible.
- **Operator Recovery Steps:**
  1. Check `GET /webhooks/events` (`dead_letters` array) to identify failed `event_id`s.
  2. Verify the downstream webhook receiver is healthy (`GET /health` returns `200`).
  3. Replay the failed event payload to `POST /api/leads/route` with the **same** `Idempotency-Key` (`event_id`).
  4. Verify `HTTP 200` (`delivered` or `delivered_after_retry`), and confirm a second replay returns `duplicate_skipped`.

---

## 4. Escalation & Limitations
- **In-Memory State:** `idempotency_cache` and `dead_letters` live in server memory and export to JSON logs on test completion; production deployment would back these with persistent storage (e.g., Redis/PostgreSQL).
- **Escalation:** Any unrecoverable `502` after 2 manual replays should be escalated with the `recovery-run-log.json` trace.
