# AI Analytics Workflow

## Project scope

This project analyzes a synthetic e-commerce dataset.

It has two separate Streamlit entry points:

- `app.py`: existing non-AI dashboard.
- `ai_app.py`: AI-assisted SQL proposal, approval, execution, and summary.

AI queries use the full database, limited by the SQL being executed.
The dashboard sidebar filters do not automatically apply to AI queries.

The dataset does not represent actual company performance.

## Local prerequisites

- A compatible Python environment with the project dependencies installed.
- An existing prepared SQLite database.
- A Gemini API key and a model available to that key/project.
- Network and DNS access to the Gemini API.

This guide does not recreate the dataset or database.

## Configuration

Create a local `.env` file in the project root.

Required settings:

```dotenv
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=your_available_model_id
DATABASE_PATH=database/ecommerce.db
```

Replace the placeholder values before using AI features.

Never commit the actual `.env` file or API key.
Do not hardcode API credentials in source code.

Relative database paths are resolved from the project root.

Restart the application after changing configuration.

## Start the existing dashboard

From the project root, with the virtual environment active:

```powershell
python -m streamlit run app.py
```

## Start the AI interface

From the project root, with the virtual environment active:

```powershell
python -m streamlit run ai_app.py
```

For the simplest local workflow, run one application at a time.

## AI workflow

1. Enter a business question.
2. Click Generate SQL proposal.
3. Review the explanation, assumptions, limitations, and SQL.
4. If clarification is required, revise the question.
5. If unsupported, do not execute a query.
6. For a ready proposal, review its metric, joins, filters, and ranking.
7. Click Approve and execute SQL to execute the displayed proposal.
8. Inspect the returned table, row count, and truncation status.
9. Optionally request an AI summary.
10. Check the summary against the result table.

A proposal is not proof that its SQL is correct.
The application does not automatically execute a newly generated proposal.

Changing the question clears the previous proposal, result, and summary.
The change is processed when Streamlit receives the widget update,
such as when focus leaves the question input.

## Information sent to Gemini

Proposal generation sends:

- The business question.
- The database schema.

Summary generation sends:

- The question associated with the executed proposal.
- The executed SQL.
- Explicit scope information.
- Returned column names and result rows.

Do not enter secrets or personal information.
Review proposed queries and returned data before requesting a summary.

## Execution controls

The current executor:

- Opens SQLite in read-only mode.
- Enables query-only mode.
- Uses a restricted SQL authorizer and validation policy.
- Applies SQLite resource limits.
- Uses a progress handler for a five-second time threshold and an
  approximate 10,000,000-instruction budget.
- Returns at most 200 rows and reports truncation.

The progress-handler thresholds are checked periodically.
They are not a guarantee of an exact wall-clock cutoff.

These controls reduce execution risk.
They do not prove analytical correctness or make the application
ready for unrestricted public access.

## Summary behavior

Summary generation uses the stored execution result.
It does not rerun the SQL.

The interface does not offer AI summarization for:

- Empty results.
- Truncated results.
- Results containing only missing or undefined values.

If summary generation fails, the existing query result remains available.

AI-generated text must be checked against the result table.

## Financial definitions

- Merchandise revenue: sum of `order_items.item_revenue`.
- Order value: `orders.final_amount`, including tax and shipping.
- Item profit: sum of `order_items.profit`.
- Item profit is not net business profit.

The proposal policy defaults unspecified revenue, sales, and item-profit
questions to Delivered orders and requires this assumption to be stated.
Review the generated SQL to confirm that the policy was followed.

## Local diagnostics

For proposal-generation failures, inspect the terminal running Streamlit.

Review diagnostic output before sharing it.
Redact API keys, tokens, authorization headers, and credential-bearing URLs.

For a hostname-resolution error such as:

```text
ConnectError: [Errno 11001] getaddrinfo failed
```

check DNS resolution:

```powershell
Resolve-DnsName generativelanguage.googleapis.com
```

A DNS failure does not by itself establish that the API key or model is invalid.

On managed networks, follow administrator policies rather than bypassing
network restrictions.

## Tests

Run UI workflow tests:

```powershell
python -m pytest tests/test_ai_app.py -q
```

Run all project tests:

```powershell
python -m pytest tests -q
```

UI workflow tests mock backend services.
They do not require live Gemini requests and do not establish that every
natural-language question produces correct SQL.

## Deployment boundary

This checkpoint is a local demonstration.

Do not expose the application publicly without separately reviewing
authentication, authorization, privacy, rate limits, API costs,
logging, and deployment security.

## Known issue

scripts/try_reviewed_query.py: the fixed category-revenue query was
interrupted by the executor's limits during testing (cause not yet
diagnosed). The Streamlit workflow executed approved queries successfully.