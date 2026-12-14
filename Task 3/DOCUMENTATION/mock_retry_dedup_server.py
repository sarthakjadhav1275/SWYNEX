"""Local mock API & webhook server with idempotency and bounded retries (SWYNEX Task 3).

Uses only Python's standard library. All inputs and endpoints are strictly local
and synthetic.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

VALID_SEGMENTS = {"Small business", "Enterprise", "Mid-market"}
VALID_STATUSES = {"closed", "pending", "open"}
REQUIRED_FIELDS = ("event_id", "lead_id", "segment", "status", "attempt")
MAX_RETRIES = 3
BASE_BACKOFF_SECONDS = 0.02


def route_lead(lead: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Validate and route a lead event using Task 1/Task 2 rules."""
    if any(
        field not in lead or lead[field] is None or str(lead[field]).strip() == ""
        for field in REQUIRED_FIELDS
    ):
        return 422, {
            "routing_state": "Manual Review",
            "assigned_owner": "Unassigned",
            "escalation_flag": False,
            "action": "Flag missing data",
            "error": "Missing or blank required field",
        }

    raw_attempt = lead["attempt"]
    if isinstance(raw_attempt, bool):
        return 400, {
            "routing_state": "Validation Failed",
            "assigned_owner": "Unassigned",
            "escalation_flag": False,
            "action": "Log error",
            "error": "Invalid attempt type (boolean)",
        }

    try:
        attempt = int(raw_attempt)
    except (TypeError, ValueError):
        return 400, {
            "routing_state": "Validation Failed",
            "assigned_owner": "Unassigned",
            "escalation_flag": False,
            "action": "Log error",
            "error": f"Non-integer attempt: {raw_attempt!r}",
        }

    segment = str(lead["segment"])
    status = str(lead["status"])
    if segment not in VALID_SEGMENTS or status not in VALID_STATUSES or not (1 <= attempt <= 3):
        return 400, {
            "routing_state": "Validation Failed",
            "assigned_owner": "Unassigned",
            "escalation_flag": False,
            "action": "Log error",
            "error": "Field value or attempt range (1-3) constraint violated",
        }

    if segment == "Enterprise":
        owner = "Enterprise Account Executive"
    elif segment == "Mid-market":
        owner = "Mid-market Account Executive"
    else:
        owner = "SMB Sales Team"

    if status == "open":
        if attempt == 1:
            state, action, esc = "New Lead", "Assign owner; schedule initial contact", False
        else:
            state, action, esc = "Stalled", "Re-engage customer; send re-engagement email", False
    elif status == "pending":
        if attempt <= 2:
            state, action, esc = "In Progress", "Follow up; schedule follow-up meeting", False
        else:
            state, action, esc = "Escalated", "Notify team lead; escalate for resolution", True
    else:
        state, action, esc = "Closed", "Record closure; document reason", False

    return 200, {
        "event_id": str(lead["event_id"]),
        "lead_id": str(lead["lead_id"]),
        "segment": segment,
        "status": status,
        "attempt": attempt,
        "routing_state": state,
        "assigned_owner": owner,
        "escalation_flag": esc,
        "action": action,
    }


class MockState:
    """Thread-safe store for idempotency cache, webhooks, and dead-letter logs."""

    def __init__(self, base_url: str = "") -> None:
        self.base_url = base_url
        self.lock = threading.Lock()
        self.idempotency_cache: dict[str, dict[str, Any]] = {}
        self.webhook_events: list[dict[str, Any]] = []
        self.dead_letters: list[dict[str, Any]] = []
        self.simulated_failures_remaining: dict[str, int] = {}


def dispatch_webhook_with_retries(
    state: MockState,
    wh_payload: dict[str, Any],
    max_retries: int = MAX_RETRIES,
) -> tuple[str, int]:
    """Send webhook with bounded retries on transient 5xx/network errors."""
    attempts_used = 0
    for retry_idx in range(max_retries):
        attempts_used = retry_idx + 1
        req = urllib.request.Request(
            f"{state.base_url}/webhooks/lead-routed",
            data=json.dumps(wh_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    status_label = "delivered" if attempts_used == 1 else "delivered_after_retry"
                    return status_label, attempts_used
        except urllib.error.HTTPError as exc:
            if 400 <= exc.code < 500:
                return f"non_retryable_http_{exc.code}", attempts_used
        except urllib.error.URLError:
            pass

        if retry_idx < max_retries - 1:
            time.sleep(BASE_BACKOFF_SECONDS * (2**retry_idx))

    with state.lock:
        state.dead_letters.append(
            {
                "webhook_id": wh_payload.get("webhook_id", ""),
                "event_id": wh_payload.get("data", {}).get("event_id", ""),
                "attempts": attempts_used,
                "reason": f"Exhausted max_retries={max_retries}",
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
    return "retry_exhausted_dead_letter", attempts_used


def make_handler(state: MockState) -> type[BaseHTTPRequestHandler]:
    class MockHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, body: dict[str, Any]) -> None:
            encoded = json.dumps(body, indent=2).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _read_json(self) -> dict[str, Any] | None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else None
            except json.JSONDecodeError:
                return None

        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(200, {"status": "ok", "service": "swynex-task3-retry-dedup"})
            elif self.path == "/webhooks/events":
                with state.lock:
                    events = list(state.webhook_events)
                    dead_letters = list(state.dead_letters)
                    cache_size = len(state.idempotency_cache)
                self._send_json(
                    200,
                    {
                        "webhook_count": len(events),
                        "idempotency_keys_cached": cache_size,
                        "dead_letter_count": len(dead_letters),
                        "events": events,
                        "dead_letters": dead_letters,
                    },
                )
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            payload = self._read_json()
            if payload is None:
                self._send_json(400, {"error": "Invalid JSON object"})
                return

            if self.path == "/api/leads/route":
                code, result = route_lead(payload)
                if code != 200:
                    result["dedup_status"] = "not_applicable_invalid"
                    result["retry_attempts"] = 0
                    result["delivery_status"] = "not_dispatched"
                    result["idempotency_key"] = str(payload.get("event_id", ""))
                    self._send_json(code, result)
                    return

                idem_key = str(self.headers.get("Idempotency-Key") or result["event_id"])
                with state.lock:
                    cached = state.idempotency_cache.get(idem_key)

                if cached is not None:
                    dup_resp = dict(cached)
                    dup_resp["dedup_status"] = "duplicate_skipped"
                    self._send_json(200, dup_resp)
                    return

                sim_failures = int(self.headers.get("X-Simulate-Transient-Failures", "0") or 0)
                if sim_failures > 0:
                    with state.lock:
                        state.simulated_failures_remaining[idem_key] = sim_failures

                webhook_id = f"WH-{result['event_id']}"
                wh_payload = {
                    "webhook_id": webhook_id,
                    "idempotency_key": idem_key,
                    "event_type": "lead.routed",
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "data": result,
                }
                delivery_status, retry_attempts = dispatch_webhook_with_retries(state, wh_payload)

                result["idempotency_key"] = idem_key
                result["dedup_status"] = "new"
                result["retry_attempts"] = retry_attempts
                result["delivery_status"] = delivery_status
                result["webhook_id"] = webhook_id

                # Only cache successful deliveries so dead-lettered events can be replayed later
                if delivery_status in ("delivered", "delivered_after_retry"):
                    with state.lock:
                        state.idempotency_cache[idem_key] = dict(result)
                    self._send_json(200, result)
                else:
                    self._send_json(502, result)

            elif self.path == "/webhooks/lead-routed":
                idem_key = str(payload.get("idempotency_key", ""))
                with state.lock:
                    rem = state.simulated_failures_remaining.get(idem_key, 0)
                    if rem > 0:
                        state.simulated_failures_remaining[idem_key] = rem - 1
                        fail = True
                    else:
                        fail = False
                if fail:
                    self._send_json(503, {"error": "Simulated transient webhook failure"})
                    return

                with state.lock:
                    state.webhook_events.append(payload)
                self._send_json(200, {"received": True, "webhook_id": payload.get("webhook_id", "")})
            else:
                self._send_json(404, {"error": "Not found"})

    return MockHandler


def start_server(host: str = "127.0.0.1", port: int = 0) -> tuple[ThreadingHTTPServer, MockState, threading.Thread]:
    state = MockState()
    server = ThreadingHTTPServer((host, port), make_handler(state))
    actual_port = server.server_address[1]
    state.base_url = f"http://{host}:{actual_port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, state, thread


if __name__ == "__main__":
    srv, st, _ = start_server(port=8788)
    print(f"SWYNEX Task 3 retry+dedup server listening on {st.base_url}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
