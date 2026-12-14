# SWYNEX Task 3: AI Workflow Automation Internship

## Add Retries and Deduplication

### Overview
This folder contains the deliverables for **Task 3** of the AI Workflow Automation Internship: adding **`event_id`-based idempotency (deduplication)** and **bounded retries (`MAX_RETRIES = 3`)** on top of the Task 2 mock API and webhook pipeline.

### Project Structure

```
Task 3/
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
├── DOCUMENTATION/                         # Retry & dedup implementation + evidence
│   ├── mock_retry_dedup_server.py         # Idempotent HTTP API + bounded-retry webhook dispatcher
│   ├── run_retry_dedup_tests.py           # Reproducible test runner (24 leads + 5 replays + 6 tests)
│   ├── working-retry-dedup-output.csv     # 24 routed records with dedup & retry metadata
│   ├── dedup-and-retry-log.json           # Idempotency & dead-letter audit log
│   ├── validation-results.csv             # 6 validation cases with observed evidence
│   ├── CHANGES-EXPLANATION.md             # Assumptions, decisions, and limitations
│   ├── TASK3-EXPLANATION.md               # Visual walkthrough & LinkedIn draft
│   └── assets/                            # Rendered architecture & evidence PNGs
└── README.md                              # Task 3 overview and instructions
```

### How to Reproduce Locally

No third-party packages are required (Python 3.10+ standard library only):

```bash
python "Task 3/DOCUMENTATION/run_retry_dedup_tests.py"
```

Expected output:
```text
SUCCESS: 24/24 routed + 5/5 duplicates skipped + 6/6 validation cases passed (dead_letters=1).
```

### Key Guarantees
- **Idempotency (`event_id`):** Re-sending any already-delivered `event_id` returns `HTTP 200` (`dedup_status=duplicate_skipped`) and emits **zero** duplicate webhooks.
- **Bounded Retries (`MAX_RETRIES = 3`):** Transient `5xx` failures retry up to 3 times with exponential backoff; persistent failures stop cleanly in `dead_letters`.
- **No Retries on `4xx`:** Missing (`422`) or invalid (`400`) inputs fail fast with `retry_attempts=0`.

### Contact Information
- Project: support@swynex.com
- Role: AI Workflow Automation Intern
