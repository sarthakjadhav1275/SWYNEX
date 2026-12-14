# Changes Explanation — Task 3 (Add Retries and Deduplication)

## Original Input & Preceding Baseline
- **Primary Input:** `PDATA/practice-data.csv` (24 synthetic records, 5 fields: `event_id`, `lead_id`, `segment`, `status`, `attempt`).
- **Preceding Task Output:** `../Task 2/DOCUMENTATION/working-integration-output.csv` used to verify routing parity (`routing_state`, `assigned_owner`).
- **No modifications made to original `PDATA/` files.**

## Design Decisions & Assumptions
1. **Idempotency Key (`event_id`):**
   - `POST /api/leads/route` uses the `Idempotency-Key` header (defaulting to `event_id`) to deduplicate repeat deliveries.
   - Only **successfully delivered** routes (`200`) are cached in `idempotency_cache`. Replaying an already-completed `event_id` returns `HTTP 200` with `dedup_status: "duplicate_skipped"` and **never** dispatches a duplicate webhook.
2. **Bounded Retries (`MAX_RETRIES = 3`):**
   - Transient `5xx` or network errors during webhook dispatch retry up to `3` total attempts with exponential backoff (`0.02s * 2**(attempt-1)`).
   - Client validation errors (`400`, `422`) are **never retried** (`retry_attempts = 0`).
   - If all 3 attempts fail, the server stops cleanly, returns `HTTP 502` (`retry_exhausted_dead_letter`), and records the event in `dead_letters` so it is not cached as delivered and can be replayed later.

## Working Outputs Created
- `DOCUMENTATION/mock_retry_dedup_server.py` — Local HTTP + webhook server with idempotency cache and bounded retries.
- `DOCUMENTATION/run_retry_dedup_tests.py` — Automated test runner executing 24 practice records, 5 duplicate replays, and 6 validation cases.
- `DOCUMENTATION/working-retry-dedup-output.csv` — All 24 routed records with `idempotency_key`, `dedup_status`, `retry_attempts`, and `delivery_status`.
- `DOCUMENTATION/dedup-and-retry-log.json` — Summary of cached keys, replay checks, and dead-letter records.
- `DOCUMENTATION/validation-results.csv` — 6 validation cases (`T01`–`T06`) with observed evidence.

## Limitations
- Local `127.0.0.1` sandbox only; uses an in-memory idempotency cache and dead-letter list (exporting to `dedup-and-retry-log.json` at the end of the run).
- Requires Python 3.10+ (standard library only, zero external packages).
