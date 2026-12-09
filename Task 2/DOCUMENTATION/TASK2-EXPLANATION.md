# Task 2 Explanation — Connect Mock APIs and Webhooks

**Program:** SWYNEX Technologies — AI Workflow Automation Internship (Curriculum V2 / Task 02)  
**Public Repository:** https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%202  
**Task Folder:** [Task 2](../README.md)

---

## 1. What Is Task 2?

Task 2 (**Connect mock APIs and webhooks**) builds directly on the Task 1 lead routing specification by turning the static routing rules into a **live, local HTTP API + webhook event pipeline** using only Python's standard library.

---

## 2. Architecture & Endpoints

![Local Mock API & Webhook Architecture](assets/01-mock-api-webhook-architecture.png)

- `GET /health` → Returns `200 OK` service status.
- `POST /api/leads/route` → Validates `event_id`, `lead_id`, `segment`, `status`, and `attempt`:
  - **Valid (`200 OK`)**: Assigns owner & state, then dispatches a `lead.routed` webhook to `/webhooks/lead-routed`.
  - **Missing/blank field (`422`)**: Returns `Manual Review` and does **not** dispatch a webhook.
  - **Constraint violation (`400`)**: Returns `Validation Failed` and does **not** dispatch a webhook.
- `POST /webhooks/lead-routed` → Receives and records `lead.routed` event payloads.
- `GET /webhooks/events` → Returns all captured webhook deliveries.

---

## 3. Execution & Validation Evidence

![Mock API & Webhook Execution Results](assets/02-integration-validation-evidence.png)

- **24 / 24** synthetic records from `practice-data.csv` routed with `HTTP 200` and **100% parity** with Task 1's `working-practice-data.csv`.
- **24 / 24** `lead.routed` webhooks delivered and logged in [webhook-log.json](webhook-log.json).
- **6 / 6** validation test cases (`T01`–`T06`) passed in [validation-results.csv](validation-results.csv).

---

## 4. Ready-to-Post LinkedIn Draft

```text
Just completed Task 2 of my AI Workflow Automation Internship with SWYNEX Technologies: connecting local Mock APIs and Webhooks for the Lead Routing pipeline!

Building on Task 1's routing rules, I implemented a zero-dependency Python HTTP + Webhook service that:
• Exposes local REST endpoints (GET /health, POST /api/leads/route, POST /webhooks/lead-routed, GET /webhooks/events)
• Enforces strict input validation (HTTP 422 for missing fields → Manual Review, HTTP 400 for constraint violations → Validation Failed) without silent defaults
• Dispatches and logs live lead.routed webhook events for every valid route
• Verified 24/24 synthetic lead records with 100% Task 1 parity + 6/6 API/webhook edge-case tests

Code, webhook logs, and validation evidence are public on GitHub:
https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%202

#WorkflowAutomation #APIIntegration #Webhooks #Python #AIAutomation #SWYNEX #Internship
```
