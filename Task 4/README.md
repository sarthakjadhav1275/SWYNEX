# SWYNEX Task 4: AI Workflow Automation Internship

## Test and Document Workflow (Runbook)

### Overview
This folder contains the deliverables for **Task 4** of the AI Workflow Automation Internship: testing repeated events and failure recovery without real outreach, and documenting an operational **Runbook** (`DOCUMENTATION/RUNBOOK.md`).

### Project Structure

```
Task 4/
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
├── DOCUMENTATION/                         # Runbook, recovery tests & evidence
│   ├── RUNBOOK.md                         # Operational Runbook & incident playbooks
│   ├── test_workflow_recovery.py          # Repeated-event & recovery test suite
│   ├── working-test-recovery-output.csv   # 24 leads (first pass + repeat pass)
│   ├── recovery-run-log.json              # Machine-readable recovery audit log
│   ├── validation-results.csv             # 6 validation & recovery cases (T01-T06)
│   ├── CHANGES-EXPLANATION.md             # Assumptions, setup, and limitations
│   ├── TASK4-EXPLANATION.md               # Visual walkthrough & LinkedIn draft
│   └── assets/                            # Rendered Swiss-style PNG visuals
└── README.md                              # Task 4 overview and instructions
```

### How to Reproduce Locally

No third-party packages are required (Python 3.10+ standard library only):

```bash
python "Task 4/DOCUMENTATION/test_workflow_recovery.py"
```

Expected output:
```text
SUCCESS: 24/24 routed + 24/24 repeat-skipped + 6/6 validation & recovery cases passed.
```

### Requirements Verification
- ✅ **Runbook present** — [DOCUMENTATION/RUNBOOK.md](DOCUMENTATION/RUNBOOK.md)
- ✅ **Repeated events & failure recovery without real outreach** — `24/24` repeat-skipped + `T05`/`T06` dead-letter capture & safe replay on `127.0.0.1`
- ✅ **At least three validation cases with evidence** — `6/6` cases (`T01`–`T06`) in `DOCUMENTATION/validation-results.csv`
- ✅ **Submission hygiene** — Synthetic data only, zero credentials, zero real outreach

### Contact Information
- Project: support@swynex.com
- Role: AI Workflow Automation Intern
