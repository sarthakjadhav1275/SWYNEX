# Lead Routing Workflow Map

## Project Context
Simulated lead routing project with 24 practice records across 5 fields: event_id, lead_id, segment, status, attempt.

## Routing Classes

| Segment        | Assigned Owner               | Responsibilities                          |
|----------------|-------------------------------|-------------------------------------------|
| Enterprise     | Enterprise Account Executive  | High-value client management             |
| Mid-market     | Mid-market Account Executive  | Mid-sized business engagement            |
| Small business | SMB Sales Team                | Small business outreach and trials       |

## Routing States

| Status        | Attempt | State             | Action                     | Owner Action                          |
|---------------|---------|-------------------|----------------------------|---------------------------------------|
| open          | 1       | New Lead          | Assign owner              | Schedule initial contact             |
| open          | 2-3     | Stalled           | Re-engage customer        | Send re-engagement email             |
| pending       | 1-2     | In Progress       | Follow up                 | Schedule follow-up meeting            |
| pending       | 3       | Escalated         | Notify team lead          | Escalate to team lead for resolution  |
| closed        | 1-3     | Closed            | Record closure            | Document closure reason              |
| Missing input | Any     | Manual Review     | Flag missing data         | Investigate missing data             |
| Invalid input | Any     | Validation Failed | Log error                 | Correct invalid data                 |

## Input Validation Rules

1. **Field Validation**:
   - All fields must be present
   - Segment must be one of: "Small business", "Enterprise", "Mid-market"
   - Status must be one of: "closed", "pending", "open"
   - Attempt must be an integer between 1 and 3

2. **Data Quality Checks**:
   - Missing values → Manual Review
   - Invalid values → Validation Failed

## State Transition Diagram

```mermaid
flowchart TD
    A[Receive Lead] --> B[Validate Input]
    B -->|Valid| C[Check Segment]
    B -->|Missing Input| S[Manual Review]
    B -->|Invalid Input| D[Validation Failed]
    C -->|Enterprise| E[Enterprise AE]
    C -->|Mid-market| F[Mid-market AE]
    C -->|Small business| G[SMB Team]
    E --> H[Check Status + Attempt]
    F --> H
    G --> H
    H -->|open/1| I[New Lead]
    H -->|open/2-3| J[Stalled]
    H -->|pending/1-2| K[In Progress]
    H -->|pending/3| L[Escalated]
    H -->|closed/1-3| M[Closed]
    I -->|Assign Owner| N[Schedule Initial Contact]
    J -->|Re-engage| O[Send Re-engagement Email]
    K -->|Follow Up| P[Schedule Follow-up Meeting]
    L -->|Notify Lead| Q[Escalate to Team Lead]
    M -->|Document| R[Record Closure]
    S -->|Flag Missing Data| T[Investigate Missing Data]
    D -->|Log Error| U[Correct Invalid Data]
```

## Routing Logic Implementation

```python
# Pseudocode for routing logic
def route_lead(lead):
    required_fields = ("event_id", "lead_id", "segment", "status", "attempt")
    if any(
        field not in lead or lead[field] is None or str(lead[field]).strip() == ""
        for field in required_fields
    ):
        return {"state": "Manual Review", "action": "Flag missing data"}

    # Validate field values
    valid_segments = {"Small business", "Enterprise", "Mid-market"}
    valid_statuses = {"closed", "pending", "open"}

    try:
        attempt = int(lead["attempt"])
    except (TypeError, ValueError):
        return {"state": "Validation Failed", "action": "Log error"}

    if (
        isinstance(lead["attempt"], bool)
        or lead["segment"] not in valid_segments
        or lead["status"] not in valid_statuses
        or not (1 <= attempt <= 3)
    ):
        return {"state": "Validation Failed", "action": "Log error"}

    # Determine owner
    if lead["segment"] == "Enterprise":
        owner = "Enterprise Account Executive"
    elif lead["segment"] == "Mid-market":
        owner = "Mid-market Account Executive"
    else:
        owner = "SMB Sales Team"

    # Determine state and action
    if lead["status"] == "open":
        if attempt == 1:
            return {"state": "New Lead", "owner": owner, "action": "Assign owner"}
        else:
            return {"state": "Stalled", "owner": owner, "action": "Re-engage customer"}

    elif lead["status"] == "pending":
        if attempt <= 2:
            return {"state": "In Progress", "owner": owner, "action": "Follow up"}
        else:
            return {"state": "Escalated", "owner": owner, "action": "Notify team lead"}

    else:  # closed
        return {"state": "Closed", "owner": owner, "action": "Record closure"}
```

## Validation Cases

| Test ID | Test Case                          | Expected Result                     | Evidence                          |
|---------|------------------------------------|-----------------------------------|----------------------------------|
| T01     | Normal input - Enterprise open/1  | New Lead, Enterprise AE            | EVENT-0003                        |
| T02     | Missing input - blank segment     | Manual Review                       | Test record with empty segment     |
| T03     | Constraint violation - attempt=4   | Validation Failed                   | Modified record with attempt=4    |
| T04     | Normal input - Mid-market pending/2| In Progress, Mid-market AE          | EVENT-0018                        |
| T05     | Normal input - Small business closed/1 | Closed, SMB Team | EVENT-0001 |
| T06     | Invalid status - "unknown"       | Validation Failed                   | Test record with invalid status    |

## Implementation Notes

1. **Data Processing**:
   - Process all 24 records from practice-data.csv
   - Create working-practice-data.csv with routing decisions
   - Include validation results for all records

2. **Edge Cases**:
   - Handle missing/invalid data explicitly
   - Ensure all routing paths are covered
   - Document any assumptions made

3. **Output Format**:
   - Original data preserved
   - New columns added for routing decisions
   - Validation results recorded

4. **Quality Review**:
   - Demonstrate definition of lead routing states
   - Show owner assignment rules
   - Include at least 3 validation cases with expected/observed results