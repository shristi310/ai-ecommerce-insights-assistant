# AI E-commerce Insights Assistant

A portfolio project on a **synthetic** Indian e-commerce dataset (100,000 orders, 25,000 customers,
550 products). It has two separate Streamlit apps, plus a Power BI report (in progress).

> The data is simulated. Nothing here represents real company performance.

## What is in the project

| Part | File | Purpose |
|---|---|---|
| Dashboard | `app.py` | Non-AI dashboard with order filters, four tabs, and a CSV download |
| AI assistant | `ai_app.py` | Question -> SQL proposal -> human review -> restricted execution -> optional summary |
| Database | `database/create_database.py` | Builds and verifies the SQLite database (nine tables) |
| Data prep | `inspect_data.py`, `clean_data.py`, `validate_business_rules.py`, `prepare_shipment_metrics.py` | Inspection, typing, 82 business-rule checks, shipment diagnostics |
| Power BI | `powerbi/` | Companion report (Phase 6, not yet complete) |

## How the AI assistant works

1. You enter a business question.
2. Gemini proposes **one** SQLite `SELECT`. Nothing is executed yet.
3. You review the SQL, assumptions, and limitations.
4. Clicking **Approve and execute SQL** runs that exact SQL through a restricted executor.
5. You inspect the table (and a chart, when the result suits one).
6. You may request a summary, which uses the stored result and does not rerun the SQL.

Safety controls in the executor: read-only SQLite connection, `query_only`, a SQLite authorizer that
allows only approved tables and functions, SQL length and expression limits, a 5-second /
10,000,000-step budget, and a 200-row cap with truncation reporting. These reduce risk. They do not
prove that generated SQL is analytically correct, so review every proposal.

## Metric definitions

- **Merchandise revenue**: `SUM(order_items.item_revenue)`. Excludes tax and shipping.
- **Order value**: `orders.final_amount`. Includes tax and shipping.
- **Item profit**: `SUM(order_items.profit)`. This is not net business profit.
- **Default scope**: revenue, sales, and profit questions default to **Delivered** orders.
- **Refunds**: `payments.refund_amount` and `returns.refund_amount` are separate measures and are never added.
- **Return records**: counted across every return status. This is not a completed-return rate.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` and `GEMINI_MODEL`. `python scripts/list_gemini_models.py` lists
available models. Never commit `.env`.

The database and raw data are not in the repository. Place the source CSVs in `data/raw/`, then run:

```powershell
python clean_data.py
python prepare_shipment_metrics.py
python database/create_database.py
python database/create_database.py --verify
```

## Run

```powershell
python -m streamlit run app.py        # dashboard
python -m streamlit run ai_app.py     # AI assistant
python -m pytest tests -q             # tests
```

Run one app at a time. `tests/test_dashboard_data.py` reads the real local database, so those tests
need it built first.

## Known limitations

- 910 shipments have stored `delivery_days` that differ from their recorded date difference. All 910
  match a possible year-end-clipping pattern. This is a hypothesis, not a confirmed cause. The
  dashboard excludes these rows from delivery metrics by default.
- AI testing was limited to five questions: one successful workflow, two refund checks, and two
  policy refusals. A larger evaluation was not completed. AI output can be wrong.
- `scripts/try_reviewed_query.py` had an executor interruption (see `docs/AI_WORKFLOW.md`).
- Local demonstration only. Do not expose it publicly without a security, privacy, and cost review.
- The question, schema, and returned result rows are sent to Gemini. Do not enter secrets or personal data.

## Screenshots

_Add dashboard, AI workflow, and Power BI screenshots from `assets/` after they are captured._

## More documentation

- `docs/AI_WORKFLOW.md`: workflow, controls, diagnostics
- `docs/ACCEPTANCE_CHECKLIST.md`: recorded test results
- `reports/phase_2` to `reports/phase_4`: data preparation, database, and dashboard notes
