import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.insight_generator import (
    InsightGenerationError,
    generate_insight,
)
from src.query_executor import execute_read_only_query


QUESTION = (
    "Which 5 product categories have the highest merchandise "
    "revenue for Delivered orders?"
)

REVIEWED_SQL = """
SELECT
    p.category AS product_category,
    ROUND(
        SUM(oi.item_revenue),
        2
    ) AS total_merchandise_revenue
FROM order_items AS oi
JOIN products AS p
    ON oi.product_id = p.product_id
JOIN orders AS o
    ON oi.order_id = o.order_id
WHERE o.order_status = 'Delivered'
GROUP BY p.category
ORDER BY
    total_merchandise_revenue DESC,
    product_category ASC
LIMIT 5
"""


def main():
    print("Scope: full database; Delivered orders only.")
    print("Dashboard sidebar filters do not apply.")
    print("Dataset: synthetic.\n")

    result = execute_read_only_query(REVIEWED_SQL)

    print("QUERY RESULT")
    print(result["data"].to_string(index=False))
    print(f"\nReturned rows: {result['returned_rows']}")
    print(f"Truncated: {result['truncated']}")

    if "--summary" not in sys.argv[1:]:
        print(
            "\nNo Gemini request was made. "
            "Add --summary to request an AI explanation."
        )
        return

    print("\nAI SUMMARY")

    try:
        summary = generate_insight(QUESTION, result)
    except InsightGenerationError as error:
        print(str(error))
        print("The query result above remains available.")
        return

    print(summary)


if __name__ == "__main__":
    main()