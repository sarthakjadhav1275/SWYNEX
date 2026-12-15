# Task 4 Explanation — Test and Document Workflow (Runbook)

**Program:** SWYNEX Technologies — AI Workflow Automation Internship (Curriculum V2 / Task 04)  
**Public Repository:** https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%204  
**Task Folder:** [Task 4](../README.md)

---

## 1. What Is Task 4?

Task 4 (**Test and document workflow**) proves the Lead Routing pipeline can survive **full repeated batches** and **downstream failure recovery** in a local sandbox (zero real outreach), and packages the operating procedures into a clear **Runbook** ([RUNBOOK.md](RUNBOOK.md)).

---

## 2. Runbook & Failure Recovery Flow

![Runbook & Failure Recovery Flow](assets/01-runbook-recovery-flow.png)

- **Repeated Events (`24/24`):** Replaying the entire 24-lead batch returns `duplicate_skipped` for every record with **0 extra webhooks**.
- **Dead-Letter Capture & Safe Replay (`T05` → `T06`):** When a downstream `503` exhausts `MAX_RETRIES = 3`, the event lands in `dead_letters` (`HTTP 502`) without polluting `idempotency_cache`. Once healthy, replaying via the Runbook delivers the event (`HTTP 200`) and immediately locks it into `idempotency_cache` so subsequent replays are skipped.

---

## 3. Validation & Recovery Evidence

![Task 4 Validation & Recovery Evidence](assets/02-task4-validation-evidence.png)

- **24 / 24** practice leads routed & **24 / 24** repeat-skipped.
- **6 / 6** validation & recovery cases (`T01`–`T06`) passed in [validation-results.csv](validation-results.csv).

---

## 4. Ready-to-Post LinkedIn Draft

```text
Just completed Task 4 of my AI Workflow Automation Internship with @SWYNEX Technologies: testing repeated events, failure recovery, and writing the operational Runbook for the Lead Routing pipeline!

Building on Tasks 1–3, I verified end-to-end resilience in a local sandbox (zero real outreach):
• Full Repeat-Batch Test: Replayed all 24 leads — 24/24 returned duplicate_skipped with 0 extra webhooks
• Dead-Letter & Safe Replay Recovery: Simulated 503 exhaustion (HTTP 502 → dead_letters), then recovered cleanly via Runbook replay (HTTP 200) and locked the event in the idempotency cache
• Operational Runbook: Documented pre-flight checks, incident playbooks (422, 400, duplicate_skipped, 502), and rollback/replay steps

Runbook, test suite, and validation evidence are public on GitHub:
https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%204

#SWYNEX #Internship #WorkflowAutomation #Runbook #ReliabilityEngineering #Python #AIAutomation
```
