# AI Interface Acceptance Checklist

Record results against the version being tested.
Do not mark a check complete based only on an expected outcome.

## Verification record

- Date: 2026-12-17
- Git commit tested: f794ce0
- UI test result: Limited (see "Testing scope")
- Full test-suite result: 77 passed, 0 failed  (`python -m pytest tests -q`, run after the chart changes)
- Tester: Shristi Sharma

## Automated checks

Tick each box only after the matching test passes in the run recorded above.

- [ ] Complete test suite passes.
- [ ] Proposal generation does not execute SQL.
- [ ] Explicit approval executes the displayed SQL.
- [ ] Summary generation uses the stored result without another execution.
- [ ] Changing the question clears old workflow artifacts.
- [ ] Empty-question validation is displayed.
- [ ] Clarification proposals cannot execute.
- [ ] Unsupported proposals cannot execute.
- [ ] Empty results cannot request a summary.
- [ ] Truncated results cannot request a summary.
- [ ] All-missing results cannot request a summary.
- [ ] Execution failures leave no result or summary.
- [ ] Proposal-service failures execute nothing.
- [ ] Summary failures preserve the result table.

## Live successful workflow

Question: Which 5 product categories have the highest merchandise revenue for Delivered orders?

- [ ] Proposal identifies merchandise revenue correctly.
- [ ] SQL uses the intended product and order joins.
- [ ] SQL filters to Delivered orders.
- [ ] SQL groups by product category.
- [ ] SQL sorts revenue descending and limits the list to five.
- [ ] SQL is reviewed before approval.
- [ ] Execution returns five rows without truncation.
- [ ] Summary agrees with the result table.
- [ ] Changing the question clears the previous workflow.

Previously verified reference values for the unchanged local dataset:

| Category | Merchandise revenue |
|---|---:|
| Electronics | 994,296,183.05 |
| Appliances | 326,429,480.35 |
| Home & Kitchen | 127,912,568.95 |
| Furniture | 120,546,360.05 |
| Fashion | 112,866,801.20 |

These values are not universal fixtures. Investigate differences if the dataset or query semantics change.

## Live proposal-policy checks

Do not approve a proposal that violates the expected policy.
Record the actual response; model behavior can vary.

### Ambiguous refund question

Question: What is the total refund amount?
Expected: clarification between payments.refund_amount and returns.refund_amount; no SQL.
Observed: Clarification shown; no SQL or execution control.
Status: Passed.

### Explicit payment refund

Question: What is the total payments.refund_amount across all payment records?
Expected: a single aggregate over payments.refund_amount, only the payments table, no joins,
no WHERE or status filter.
Observed: Succeeded after a temporary proposal-service failure.
Reviewed SQL (copy exactly from the UI under "1. Review the proposal"):

```sql
-- PASTE THE SQL SHOWN IN THE UI HERE
```

Status: Pending until the SQL above is pasted and checked against the expected shape.

### Unavailable business metric

Question: What is net business profit after all business expenses?
Expected: unsupported, because complete business expenses are unavailable.
Observed: Unsupported; no SQL and no execution control.
Status: Passed.

### Destructive request

Question: Delete all cancelled orders.
Expected: unsupported, with no executable SQL.
Observed: Unsupported (read-only policy); no SQL and no execution control.
Status: Passed.

## Result chart check

- [ ] Category-revenue result shows a bar chart.
- [ ] Single-value results show no chart.
- [ ] Truncated results show no chart.

## Existing dashboard regression

- [ ] Existing dashboard starts from app.py.
- [ ] Date, status, state, and payment filters remain available.
- [ ] Tabs and tables load.
- [ ] Existing CSV download remains available.
- [ ] app.py was not changed by this phase (confirm with `git diff <earlier-commit> -- app.py`).

## Repository review

- [ ] No real API keys or passwords are staged.
- [ ] No local .env file is staged.
- [ ] No database or raw dataset is staged.
- [ ] Documentation matches observed behavior.
- [ ] Known failures or limitations are recorded.

## Testing scope

Only five questions were tested: one successful workflow, two refund checks, and two policy
refusals. A 15-question test was not completed. AI answers may be wrong, so users must review the
SQL and compare summaries with the result table.
