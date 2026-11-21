from contextlib import closing
from pathlib import Path
import sqlite3
import time

import pandas as pd

from src.config import DATABASE_PATH
from src.sql_validator import (
    SQLValidationError,
    analytics_authorizer,
    validate_sql,
)

MAX_RESULT_ROWS = 200
QUERY_TIMEOUT_SECONDS = 5.0
MAX_VM_STEPS = 10_000_000
PROGRESS_INTERVAL = 1_000


class QueryExecutionError(RuntimeError):
    """Raised when a validated query cannot complete."""


def execute_read_only_query(sql, database_path=None):
    """Validate and execute SQL with restricted SQLite permissions."""
    path = Path(
        DATABASE_PATH if database_path is None else database_path
    ).resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Database not found: {path}")

    uri = path.as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True, timeout=2.0)
    ) as connection:
        connection.execute("PRAGMA query_only = ON")
        connection.execute("PRAGMA trusted_schema = OFF")

        connection.setlimit(
            sqlite3.SQLITE_LIMIT_SQL_LENGTH,
            20_000,
        )
        connection.setlimit(
            sqlite3.SQLITE_LIMIT_LENGTH,
            1_000_000,
        )
        connection.setlimit(
            sqlite3.SQLITE_LIMIT_COLUMN,
            100,
        )
        connection.setlimit(
            sqlite3.SQLITE_LIMIT_EXPR_DEPTH,
            50,
        )

        connection.set_authorizer(analytics_authorizer)

        started_at = time.monotonic()
        deadline = started_at + QUERY_TIMEOUT_SECONDS

        progress_calls = 0
        interruption_reason = None

        def stop_expensive_query():
            nonlocal progress_calls, interruption_reason

            progress_calls += 1
            estimated_steps = progress_calls * PROGRESS_INTERVAL

            if time.monotonic() >= deadline:
               interruption_reason = (
                   f"time limit reached ({QUERY_TIMEOUT_SECONDS:.1f} seconds)"
               )
               return 1

            if estimated_steps >= MAX_VM_STEPS:
                interruption_reason = (
                    f"SQLite instruction budget reached "
                    f"({MAX_VM_STEPS:,} approximate VM steps)"
               )
                return 1

            return 0

        connection.set_progress_handler(
            stop_expensive_query,
            PROGRESS_INTERVAL,
        )

        def limit_error_message():
            elapsed = time.monotonic() - started_at
            estimated_steps = progress_calls * PROGRESS_INTERVAL

            return (
                f"Query stopped: {interruption_reason}. "
                f"Elapsed: {elapsed:.2f} seconds. "
                f"Approximate SQLite VM steps: {estimated_steps:,}."
            )

        try:
            cleaned_sql = validate_sql(sql, connection)

            with closing(connection.execute(cleaned_sql)) as cursor:
                if cursor.description is None:
                    raise QueryExecutionError(
                        "The query did not return a result table."
                    )

                columns = [
                    description[0]
                    for description in cursor.description
                ]

                if len(columns) != len(set(columns)):
                    raise QueryExecutionError(
                        "Result columns must have unique names. "
                        "Use explicit SQL aliases."
                    )

                rows = cursor.fetchmany(MAX_RESULT_ROWS + 1)

        except SQLValidationError as error:
            if interruption_reason is not None:
                raise QueryExecutionError(
                    limit_error_message()
                ) from error

            raise

        except sqlite3.Error as error:
            if interruption_reason is not None:
                raise QueryExecutionError(
                    limit_error_message()
                ) from error

            raise QueryExecutionError(
                f"The query could not complete: {error}"
            ) from error
    truncated = len(rows) > MAX_RESULT_ROWS

    frame = pd.DataFrame(
        rows[:MAX_RESULT_ROWS],
        columns=columns,
    )

    return {
        "sql": cleaned_sql,
        "data": frame,
        "truncated": truncated,
        "returned_rows": len(frame),
    }