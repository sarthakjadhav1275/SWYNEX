# Task 1 Explanation — Simulated Lead Routing Workflow Map

**Program:** SWYNEX Technologies — AI Workflow Automation Internship (Curriculum V2 / Task 01)  
**Public Repository:** https://github.com/sarthakjadhav1275/SWYNEX  
**Task Folder:** [Task 1](../README.md)

---

## 1. What Is Task 1?

Task 1 (**Map workflow**) is a simulated **lead routing automation** project. Given 24 synthetic CRM lead events (`practice-data.csv`) with 5 fields (`event_id`, `lead_id`, `segment`, `status`, `attempt`), the goal is to:

1. Define clear **lead routing states** and **owner assignment rules**.
2. Preserve all original input fields and values without silent replacement.
3. Document assumptions, constraints, and edge-case behavior so any reviewer can reproduce the logic.
4. Enrich the dataset (`working-practice-data.csv`) with routing decisions and prove correctness with at least 3 validation cases (normal, missing/empty, and constraint violation).

---

## 2. Workflow Architecture & Routing Rules

Every incoming lead passes through a deterministic 3-stage pipeline: **Input Validation → Owner Assignment → State & Action Resolution**.

![Lead Routing Architecture & State Machine](assets/01-workflow-architecture.png)

### Owner Assignment (by `segment`)
| Segment | Assigned Owner | Responsibility |
|---|---|---|
| `Enterprise` | Enterprise Account Executive | High-value client management |
| `Mid-market` | Mid-market Account Executive | Mid-sized business engagement |
| `Small business` | SMB Sales Team | Small business outreach and trials |

### Routing States (by `status`, `attempt`, and data quality)
| Input Condition | Routing State | Owner / System Action |
|---|---|---|
| `status = open`, `attempt = 1` | **New Lead** | Assign owner · Schedule initial contact |
| `status = open`, `attempt = 2–3` | **Stalled** | Re-engage customer · Send re-engagement email |
| `status = pending`, `attempt = 1–2` | **In Progress** | Follow up · Schedule follow-up meeting |
| `status = pending`, `attempt = 3` | **Escalated** | Notify team lead · Escalate for resolution |
| `status = closed`, `attempt = 1–3` | **Closed** | Record closure · Document closure reason |
| Missing / blank required field | **Manual Review** | Flag missing data (no silent replacement) |
| Invalid `segment`, `status`, or `attempt ∉ {1, 2, 3}` | **Validation Failed** | Log error · Correct invalid data |

---

## 3. Practice Data Output & Distribution

All **24 synthetic records** in `PDATA/practice-data.csv` were processed into `DOCUMENTATION/working-practice-data.csv` with 4 added columns (`routing_state`, `assigned_owner`, `escalation_flag`, `notes`):

![Routing Distribution & Enriched Dataset Summary](assets/02-routing-data-summary.png)

- **Balanced Segments:** 8 `Enterprise`, 8 `Mid-market`, 8 `Small business`.
- **State Distribution:** 4 `New Lead`, 5 `In Progress`, 2 `Stalled`, 4 `Escalated`, 9 `Closed`.
- **Escalation Flag:** `True` strictly for the 4 `Escalated` records (`pending` at `attempt = 3`).

---

## 4. Validation & Verification Evidence

To verify both normal paths and failure modes, 6 validation cases (`T01`–`T06`) were recorded in `DOCUMENTATION/validation-results.csv`, and the Python `route_lead()` implementation in `DOCUMENTATION/corrected_workflow-map.md` was executed against all 24 dataset rows plus 6 edge cases:

![Validation Test Suite & Evidence](assets/03-validation-evidence.png)

- **Normal paths (`T01`, `T04`, `T05`):** Verified `New Lead`, `In Progress`, and `Closed` routing across all 3 segments.
- **Missing input (`T02`):** Blank `segment` routes to `Manual Review` rather than silently defaulting.
- **Constraint violations (`T03`, `T06`):** `attempt = 4` (exceeds max `3`) and `status = "unknown"` both route to `Validation Failed`.

---

## 5. Key Deliverables in This Folder

- [corrected_workflow-map.md](corrected_workflow-map.md) — Complete workflow map, Mermaid state diagram, and Python `route_lead()` logic
- [working-practice-data.csv](working-practice-data.csv) — Original 24 leads enriched with routing decisions
- [validation-results.csv](validation-results.csv) — 6 validation test cases with expected/observed results and evidence
- [CHANGES-EXPLANATION.md](CHANGES-EXPLANATION.md) — Design decisions, assumptions, and preserved vs. created files
- [workflow-authoring-script.js](workflow-authoring-script.js) — Declarative Ultracode-style multi-phase orchestration spec

---

## 6. Ready-to-Post LinkedIn Draft

> You can attach the 3 images in `Task 1/DOCUMENTATION/assets/` directly to this post as a carousel or multi-image post.

```text
Just completed Task 1 of my AI Workflow Automation Internship with SWYNEX Technologies: designing a deterministic Lead Routing Workflow Map.

The goal wasn't just to draw a flowchart — it was to build a reproducible, edge-case-safe routing specification from raw CRM event data.

What I built:
• 3 Segment-Driven Owner Classes (Enterprise AE, Mid-market AE, SMB Sales Team)
• 7 Explicit Routing States (New Lead, In Progress, Stalled, Escalated, Closed, Manual Review, Validation Failed)
• Strict data-hygiene rules: missing fields route to Manual Review (no silent defaults), and out-of-range attempts or unknown statuses route to Validation Failed
• Enriched all 24 synthetic lead records with routing decisions and verified 100% of records + 6 validation edge cases against the Python routing logic

Full documentation, workflow map, and validation evidence are public on GitHub:
https://github.com/sarthakjadhav1275/SWYNEX/tree/main/Task%201

#WorkflowAutomation #AIAutomation #SystemsDesign #DataQuality #SWYNEX #Internship
```
