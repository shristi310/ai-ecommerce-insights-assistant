import sqlite3

import pytest

from src.query_executor import (
    MAX_RESULT_ROWS,
    execute_read_only_query,
)
from src.sql_validator import SQLValidationError


@pytest.fixture
def sample_database(tmp_path):
    path = tmp_path / "test_ecommerce.db"

    connection = sqlite3.connect(path)

    try:
        connection.executescript(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                order_status TEXT,
                final_amount REAL
            );

            CREATE TABLE private_notes (
                note TEXT
            );

            INSERT INTO private_notes VALUES ('not for analytics');
            """
        )

        connection.executemany(
            """
            INSERT INTO orders (
                order_id,
                order_status,
                final_amount
            )
            VALUES (?, ?, ?)
            """,
            [
                ("O1", "Delivered", 100.0),
                ("O2", "Delivered", 200.0),
                ("O3", "Cancelled", 50.0),
            ],
        )

        connection.commit()
    finally:
        connection.close()

    return path


def test_select_works(sample_database):
    response = execute_read_only_query(
        "SELECT COUNT(*) AS order_count FROM orders",
        database_path=sample_database,
    )

    assert response["data"].iloc[0]["order_count"] == 3
    assert response["truncated"] is False


def test_aggregate_with_status_filter(sample_database):
    response = execute_read_only_query(
        """
        SELECT SUM(final_amount) AS delivered_order_value
        FROM orders
        WHERE order_status = 'Delivered'
        """,
        database_path=sample_database,
    )

    value = response["data"].iloc[0]["delivered_order_value"]
    assert value == 300.0


def test_nonrecursive_cte_works(sample_database):
    response = execute_read_only_query(
        """
        WITH delivered AS (
            SELECT order_id
            FROM orders
            WHERE order_status = 'Delivered'
        )
        SELECT COUNT(*) AS order_count
        FROM delivered
        """,
        database_path=sample_database,
    )

    assert response["data"].iloc[0]["order_count"] == 2


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM orders",
        "DROP TABLE orders",
        "UPDATE orders SET final_amount = 0",
        "PRAGMA table_info(orders)",
        "ATTACH DATABASE ':memory:' AS other",
        "SELECT 1; SELECT 2",
        "SELECT * FROM private_notes",
        "SELECT name FROM sqlite_master",
        "SELECT nonexistent_column FROM orders",
        "SELECT load_extension('anything')",
        "SELECT randomblob(1000000)",
        """
        WITH RECURSIVE numbers(n) AS (
            SELECT 1
            UNION ALL
            SELECT n + 1 FROM numbers WHERE n < 10
        )
        SELECT n FROM numbers
        """,
    ],
)
def test_disallowed_queries_are_rejected(sample_database, sql):
    with pytest.raises(SQLValidationError):
        execute_read_only_query(
            sql,
            database_path=sample_database,
        )


def test_keyword_in_string_is_allowed(sample_database):
    response = execute_read_only_query(
        "SELECT 'delete this label' AS label",
        database_path=sample_database,
    )

    assert response["data"].iloc[0]["label"] == "delete this label"


def test_empty_result_keeps_columns(sample_database):
    response = execute_read_only_query(
        """
        SELECT order_id
        FROM orders
        WHERE order_status = 'Unknown'
        """,
        database_path=sample_database,
    )

    assert response["data"].empty
    assert response["data"].columns.tolist() == ["order_id"]


def test_large_result_is_marked_truncated(sample_database):
    connection = sqlite3.connect(sample_database)

    try:
        connection.executemany(
            "INSERT INTO orders VALUES (?, ?, ?)",
            [
                (f"EXTRA-{index}", "Delivered", 1.0)
                for index in range(MAX_RESULT_ROWS + 10)
            ],
        )
        connection.commit()
    finally:
        connection.close()

    response = execute_read_only_query(
        "SELECT order_id FROM orders ORDER BY order_id",
        database_path=sample_database,
    )

    assert response["returned_rows"] == MAX_RESULT_ROWS
    assert response["truncated"] is True

    def test_count_from_unapproved_table_is_rejected(sample_database):
        with pytest.raises(SQLValidationError):
             execute_read_only_query(
                 "SELECT COUNT(*) AS note_count FROM private_notes",
                 database_path=sample_database,
        )


def test_rejected_write_does_not_change_database(sample_database):
    with pytest.raises(SQLValidationError):
        execute_read_only_query(
            "DELETE FROM orders",
            database_path=sample_database,
        )

    response = execute_read_only_query(
        "SELECT COUNT(*) AS order_count FROM orders",
        database_path=sample_database,
    )

    assert response["data"].iloc[0]["order_count"] == 3

def test_count_from_unapproved_table_is_rejected(sample_database):
        with pytest.raises(SQLValidationError):
            execute_read_only_query(
                "SELECT COUNT(*) AS note_count FROM private_notes",
                 database_path=sample_database,
        )
def test_instruction_budget_interrupts_query(
    sample_database,
    monkeypatch,
):
    import src.query_executor as executor

    monkeypatch.setattr(executor, "PROGRESS_INTERVAL", 1)
    monkeypatch.setattr(executor, "MAX_VM_STEPS", 1)

    # Isolate the instruction-budget check from the time limit.
    monkeypatch.setattr(
        executor,
        "QUERY_TIMEOUT_SECONDS",
        60.0,
    )

    with pytest.raises(
        executor.QueryExecutionError,
        match="instruction budget reached",
    ):
        executor.execute_read_only_query(
            "SELECT order_id FROM orders",
            database_path=sample_database,
        )