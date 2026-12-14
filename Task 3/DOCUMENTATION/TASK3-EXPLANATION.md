# Task 3 Explanation — Add Retries and Deduplication

**Program:** SWYNEX Technologies — AI Workflow Automation Internship (Curriculum V2 / Task 03)  
**Public Repository:** https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%203  
**Task Folder:** [Task 3](../README.md)

---

## 1. What Is Task 3?

Task 3 (**Add retries and deduplication**) hardens the Task 2 Lead Routing API + Webhook pipeline against two real-world distributed-systems failures:
1. **Duplicate event deliveries** → Solved using **`event_id` as an idempotency key**.
2. **Transient downstream webhook errors** → Solved using **bounded retries (`MAX_RETRIES = 3`)** with exponential backoff and a dead-letter log.

---

## 2. Architecture & Design Rules

![Idempotency & Bounded Retry Architecture](assets/01-retry-dedup-architecture.png)

- **Idempotency (`event_id`):** First-seen `event_id`s are routed, delivered, and cached (`dedup_status="new"`). Replaying the same `Idempotency-Key` returns the cached `200` response (`dedup_status="duplicate_skipped"`) and **never** dispatches a duplicate webhook.
- **Bounded Retries (`MAX_RETRIES = 3`):** Transient `503`/network errors retry up to 3 times (`0.02s`, `0.04s` backoff). If all 3 fail, the server returns `HTTP 502` (`retry_exhausted_dead_letter`) and logs to `dead_letters` without caching it as delivered.
- **Fail-Fast Validation (`400` / `422`):** Missing or invalid inputs are never retried (`retry_attempts = 0`).

---

## 3. Validation & Test Results

![Retry & Deduplication Test Results](assets/02-retry-dedup-validation.png)

- **24 / 24** synthetic leads from `practice-data.csv` routed and cached with 100% Task 2 parity.
- **5 / 5** duplicate replays skipped with **zero** extra webhooks emitted.
- **6 / 6** validation cases (`T01`–`T06`) passed in [validation-results.csv](validation-results.csv), including transient `503` recovery on attempt 3 (`T05`) and clean dead-letter exhaustion at `MAX_RETRIES = 3` (`T06`).

---

## 4. Ready-to-Post LinkedIn Draft

```text
Just completed Task 3 of my AI Workflow Automation Internship with @SWYNEX Technologies: adding Idempotency (Deduplication) and Bounded Retries to the Lead Routing pipeline!

Building on Task 2's local API & Webhook integration, I added:
• Event-ID Idempotency Key: Replaying an already-delivered event_id returns the cached 200 response (duplicate_skipped) with zero duplicate webhooks
• Bounded Retries (MAX_RETRIES = 3): Transient 503 webhook failures recover automatically with exponential backoff, while persistent failures stop cleanly in a dead-letter log (HTTP 502)
• Fail-Fast Validation: Missing (422) and invalid (400) inputs never trigger retries
• Verified 24/24 practice leads, 5/5 duplicate replays skipped, and 6/6 validation & fault-injection tests

Code, logs, and validation evidence are public on GitHub:
https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%203

#SWYNEX #Internship #WorkflowAutomation #Idempotency #Retries #Python #AIAutomation
```
