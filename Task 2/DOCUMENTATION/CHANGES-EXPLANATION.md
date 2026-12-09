# Changes Explanation — Task 2 (Connect Mock APIs and Webhooks)

## Original Input & Preceding Baseline
- **Primary Input:** `PDATA/practice-data.csv` (24 synthetic records, 5 fields: `event_id`, `lead_id`, `segment`, `status`, `attempt`).
- **Preceding Task Output:** `../Task 1/DOCUMENTATION/working-practice-data.csv` used as the baseline reference to verify parity on `routing_state`, `assigned_owner`, and `escalation_flag`.
- **No modifications made to original `PDATA/` files** — all input files are preserved as-is.

## Working Output Created
1. **`DOCUMENTATION/mock_api_webhook_server.py`**
   - Local HTTP + webhook server built with Python standard library (`http.server`, `urllib.request`, `json`).
   - Endpoints: `GET /health`, `POST /api/leads/route`, `POST /webhooks/lead-routed`, `GET /webhooks/events`.
   - Enforces Task 1 routing rules: missing/blank required fields return `HTTP 422` (`Manual Review`), invalid values or out-of-range `attempt` return `HTTP 400` (`Validation Failed`), and valid leads return `HTTP 200` and dispatch a `lead.routed` webhook.
2. **`DOCUMENTATION/run_mock_integration.py`**
   - Starts the mock server on `127.0.0.1` (ephemeral port), verifies Task 1 baseline parity across all 24 records, captures webhook deliveries, and runs 6 validation cases (`T01`–`T06`).
3. **`DOCUMENTATION/working-integration-output.csv`**
   - Original 5 fields preserved plus 6 integration columns: `routing_state`, `assigned_owner`, `escalation_flag`, `api_status_code`, `webhook_status`, `webhook_id`.
4. **`DOCUMENTATION/webhook-log.json`**
   - Full JSON log of all 24 `lead.routed` webhook payloads received by `POST /webhooks/lead-routed`.
5. **`DOCUMENTATION/validation-results.csv`**
   - 6 test cases (`T01`–`T06`) with expected results, observed HTTP/webhook outputs, and request/response evidence.

## Assumptions & Limitations
- **Local-only sandbox:** All HTTP calls and webhook deliveries run on `127.0.0.1`; no external APIs, credentials, or production CRM accounts are used.
- **Synthetic data only:** All `EVENT-*`, `LEAD-*`, and `TEST-*` records are fictional.
- **In-memory webhook store:** `GET /webhooks/events` stores deliveries in memory for the duration of the server process and exports them to `webhook-log.json` when the runner completes.
- **Zero external dependencies:** Requires only Python 3.10+.
