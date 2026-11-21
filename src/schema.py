from contextlib import closing
from pathlib import Path
import sqlite3

from src.config import DATABASE_PATH


ALLOWED_TABLES = (
    "customers",
    "orders",
    "order_items",
    "products",
    "payments",
    "returns",
    "shipments",
    "customer_reviews",
    "marketing_campaigns",
)


def get_database_schema(database_path=None):
    """Read column metadata for the approved analytics tables."""
    path = Path(
        DATABASE_PATH if database_path is None else database_path
    ).resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Database not found: {path}")

    uri = path.as_uri() + "?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as connection:
        connection.execute("PRAGMA query_only = ON")

        existing_tables = {
            row[0]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
                """
            )
        }

        missing_tables = set(ALLOWED_TABLES) - existing_tables

        if missing_tables:
            names = ", ".join(sorted(missing_tables))
            raise ValueError(f"Required analytics tables are missing: {names}")

        schema = {}

        for table in ALLOWED_TABLES:
            # Table names come only from the fixed allowlist above.
            rows = connection.execute(
                f'PRAGMA table_info("{table}")'
            ).fetchall()

            schema[table] = [
                {
                    "name": row[1],
                    "type": row[2] or "UNSPECIFIED",
                    "not_null": bool(row[3]),
                    "primary_key_position": row[5],
                }
                for row in rows
            ]

    return schema


def schema_to_text(schema):
    """Format database metadata as compact model context."""
    lines = []

    for table, columns in schema.items():
        definitions = []

        for column in columns:
            definition = f"{column['name']} {column['type']}"

            if column["primary_key_position"]:
                definition += " PRIMARY KEY"

            definitions.append(definition)

        lines.append(f"{table}({', '.join(definitions)})")

    return "\n".join(lines)