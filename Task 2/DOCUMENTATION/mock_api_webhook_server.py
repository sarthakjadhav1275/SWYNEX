"""Local mock API and webhook server for SWYNEX Task 2 (Lead Routing).

Uses only Python's standard library so reviewers can run it with zero external
dependencies. All inputs and endpoints are strictly local and synthetic.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

VALID_SEGMENTS = {"Small business", "Enterprise", "Mid-market"}
VALID_STATUSES = {"closed", "pending", "open"}
REQUIRED_FIELDS = ("event_id", "lead_id", "segment", "status", "attempt")


def route_lead(lead: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Validate and route a lead event using Task 1 rules.

    Returns (http_status_code, payload).
    """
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
    """Thread-safe in-memory store for received webhook deliveries."""

    def __init__(self, base_url: str = "") -> None:
        self.base_url = base_url
        self.lock = threading.Lock()
        self.webhook_events: list[dict[str, Any]] = []


def make_handler(state: MockState) -> type[BaseHTTPRequestHandler]:
    class MockHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, body: dict[str, Any] | list[Any]) -> None:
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
            # Keep console output clean during automated test runs.
            return

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(200, {"status": "ok", "service": "swynex-task2-mock"})
            elif self.path == "/webhooks/events":
                with state.lock:
                    events = list(state.webhook_events)
                self._send_json(200, {"count": len(events), "events": events})
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            payload = self._read_json()
            if payload is None:
                self._send_json(400, {"error": "Invalid JSON object"})
                return

            if self.path == "/api/leads/route":
                code, result = route_lead(payload)
                webhook_status = "not_dispatched"
                webhook_id = ""
                if code == 200 and state.base_url:
                    webhook_id = f"WH-{result['event_id']}"
                    wh_payload = {
                        "webhook_id": webhook_id,
                        "event_type": "lead.routed",
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "data": result,
                    }
                    req = urllib.request.Request(
                        f"{state.base_url}/webhooks/lead-routed",
                        data=json.dumps(wh_payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    try:
                        with urllib.request.urlopen(req, timeout=5) as resp:
                            webhook_status = "delivered" if resp.status == 200 else f"http_{resp.status}"
                    except urllib.error.URLError as exc:
                        webhook_status = f"failed:{exc.reason}"

                result["webhook_status"] = webhook_status
                result["webhook_id"] = webhook_id
                self._send_json(code, result)

            elif self.path == "/webhooks/lead-routed":
                with state.lock:
                    state.webhook_events.append(payload)
                self._send_json(200, {"received": True, "webhook_id": payload.get("webhook_id", "")})
            else:
                self._send_json(404, {"error": "Not found"})

    return MockHandler


def start_server(host: str = "127.0.0.1", port: int = 0) -> tuple[ThreadingHTTPServer, MockState, threading.Thread]:
    """Start the mock HTTP + webhook server in a background daemon thread."""
    state = MockState()
    server = ThreadingHTTPServer((host, port), make_handler(state))
    actual_port = server.server_address[1]
    state.base_url = f"http://{host}:{actual_port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, state, thread


if __name__ == "__main__":
    srv, st, _ = start_server(port=8787)
    print(f"SWYNEX Task 2 mock API & webhook server listening on {st.base_url}")
    print("Endpoints: GET /health | POST /api/leads/route | POST /webhooks/lead-routed | GET /webhooks/events")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()
