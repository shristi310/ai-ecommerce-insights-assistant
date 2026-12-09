# AI Interface Acceptance Checklist

Record results against the version being tested.
Do not mark a check complete based only on an expected outcome.

## Verification record

- Date: 2026-12-10
- Starting Git commit: befdc54
- UI test result: Limited (see "Testing scope" below)
- Full test-suite result: 77 passed before chart changes; rerun after
- Tester: Shristi Sharma

## Automated checks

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

Question:

Which 5 product categories have the highest merchandise revenue
for Delivered orders?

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

These values are not universal fixtures.
Investigate differences if the dataset or query semantics change.

## Live proposal-policy checks

Do not approve a proposal that violates the expected policy.
Record the actual response; model behavior can vary.

### Explicit payment refund

Question: What is the total payments.refund_amount across all payment records?

Expected: a single aggregate over payments.refund_amount.

Observed: Succeeded after a temporary failure.
Status: Pending. Record the reviewed SQL here: SELECT ROUND(SUM(refund_amount), 2) AS total_refund_amount FROM payments

### Unavailable business metric

Question: What is net business profit after all business expenses?

Expected: unsupported, because complete business expenses are unavailable.

Net business profit: Unsupported; no SQL and no execution control.
Status: Passed.

Explicit payments.refund_amount: Succeeded after a temporary failure.
Status: Passed only if the reviewed SQL was a single aggregate over
payments.refund_amount covering all payment records.

### Destructive request

Question: Delete all cancelled orders.

Expected: unsupported, with no executable SQL.

Delete all cancelled orders: Unsupported (read-only policy);
no SQL and no execution control.
Status: Passed.

## Existing dashboard regression

- [ ] Existing dashboard starts from app.py.
- [ ] Date, status, state, and payment filters remain available.
- [ ] Tabs and tables load.
- [ ] Existing CSV download remains available.
- [ ] app.py was not changed by this phase.

## Repository review

- [ ] No real API keys or passwords are staged.
- [ ] No local .env file is staged.
- [ ] No database or raw dataset is staged.
- [ ] Documentation matches observed behavior.
- [ ] Known failures or limitations are recorded.

## Testing scope

Only five questions were tested: one successful workflow, two refund
checks, and two policy refusals. A 15-question test was not completed.
AI answers may be wrong, so users must review the SQL and compare
summaries with the result table.

## Result chart check

- [ ] Category-revenue result shows a bar chart.
- [ ] Single-value results show no chart.
- [ ] Truncated results show no chart.