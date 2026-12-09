# SWYNEX Task 2: AI Workflow Automation Internship

## Connect Mock APIs and Webhooks

### Overview
This folder contains the deliverables for **Task 2** of the AI Workflow Automation Internship: integrating local mock REST API and webhook endpoints for the simulated lead routing workflow, starting from the Task 1 baseline output.

### Project Structure

```
Task 2/
├── READ/                                  # Task brief and learning guide
│   ├── task-brief.pdf
│   └── learning-guide.pdf
├── PDATA/                                 # Original input files (unchanged)
│   ├── practice-data.csv                  # 24 synthetic practice records
│   ├── data-dictionary.csv                # Field definitions
│   ├── mock-input.json                    # JSON representation
│   └── validation-template.csv            # Empty validation template
├── CHECKLIST/
│   └── submission-checklist.pdf           # Submission requirements
├── DOCUMENTATION/                         # Mock integration & deliverables
│   ├── mock_api_webhook_server.py         # Local HTTP API + webhook receiver
│   ├── run_mock_integration.py            # Reproducible end-to-end test runner
│   ├── working-integration-output.csv     # 24 routed records + webhook status
│   ├── webhook-log.json                   # 24 captured webhook payloads
│   ├── validation-results.csv             # 6 validation cases with evidence
│   ├── CHANGES-EXPLANATION.md             # Assumptions, setup, and limitations
│   ├── TASK2-EXPLANATION.md               # Visual walkthrough & LinkedIn draft
│   └── assets/                            # Rendered architecture & evidence PNGs
└── README.md                              # Task 2 overview and instructions
```

### How to Reproduce Locally

No third-party packages are required (Python 3.10+ standard library only):

```bash
python "Task 2/DOCUMENTATION/run_mock_integration.py"
```

Expected output:
```text
SUCCESS: 24/24 records routed + 24 webhooks delivered + 6/6 validation cases passed.
```

To run the mock server standalone on port `8787`:

```bash
python "Task 2/DOCUMENTATION/mock_api_webhook_server.py"
```

### Endpoints Implemented
- `GET /health` — Service health check (`200 OK`)
- `POST /api/leads/route` — Validates & routes a lead event (`200`, `400`, or `422`), and dispatches a `lead.routed` webhook on `200`
- `POST /webhooks/lead-routed` — Receives and records `lead.routed` webhook payloads
- `GET /webhooks/events` — Lists all captured webhook deliveries

### Requirements Verification
- ✅ **Integrate local mock endpoints using sample event records** — `24/24` records routed and `24/24` webhooks delivered
- ✅ **Begin from preceding task output** — Verified parity with `Task 1/DOCUMENTATION/working-practice-data.csv`
- ✅ **At least three validation cases with evidence** — `6/6` cases (`T01`–`T06`) in `DOCUMENTATION/validation-results.csv`
- ✅ **Submission hygiene** — Synthetic data only, zero credentials, local `127.0.0.1` sandbox

### Contact Information
- Project: support@swynex.com
- Role: AI Workflow Automation Intern
