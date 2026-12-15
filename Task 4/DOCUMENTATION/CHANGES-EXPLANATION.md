# Changes Explanation — Task 4 (Test and Document Workflow)

## Original Input & Preceding Baseline
- **Primary Input:** `PDATA/practice-data.csv` (24 synthetic records, 5 fields: `event_id`, `lead_id`, `segment`, `status`, `attempt`).
- **Preceding Task Output:** `../Task 3/DOCUMENTATION/working-retry-dedup-output.csv` and `../Task 3/DOCUMENTATION/mock_retry_dedup_server.py`.
- **No modifications made to original `PDATA/` files.**

## Working Outputs Created
1. **`DOCUMENTATION/RUNBOOK.md`** — Operational Runbook with sandbox guardrails (`no real outreach`), pre-flight commands, and 4 incident/recovery playbooks (`422` Manual Review, `400` Validation Failed, `duplicate_skipped`, and `502` dead-letter safe replay).
2. **`DOCUMENTATION/test_workflow_recovery.py`** — Automated test suite verifying:
   - `24/24` practice leads match Task 3 routing decisions.
   - `24/24` repeated-event replays return `duplicate_skipped` with `0` extra webhooks.
   - `T01`–`T06` validation cases including dead-letter capture (`T05`) and Runbook replay recovery + post-recovery deduplication (`T06`).
3. **`DOCUMENTATION/working-test-recovery-output.csv`** — All 24 records with `first_pass_dedup`, `repeat_pass_dedup`, and `outreach_mode="local_sandbox_no_real_outreach"`.
4. **`DOCUMENTATION/recovery-run-log.json`** — Machine-readable audit summary of the recovery run.
5. **`DOCUMENTATION/validation-results.csv`** — 6 validation cases (`T01`–`T06`) with observed evidence.

## Limitations
- Runs strictly against `127.0.0.1` in-process; no external network or CRM outreach occurs.
- Requires Python 3.10+ (standard library only).
