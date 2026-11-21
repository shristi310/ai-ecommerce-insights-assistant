import re
import sqlite3

from src.schema import ALLOWED_TABLES


MAX_SQL_LENGTH = 12_000

ALLOWED_FUNCTIONS = frozenset(
    {
        "abs",
        "avg",
        "coalesce",
        "count",
        "date",
        "datetime",
        "ifnull",
        "instr",
        "julianday",
        "length",
        "lower",
        "ltrim",
        "max",
        "min",
        "nullif",
        "replace",
        "round",
        "rtrim",
        "strftime",
        "substr",
        "substring",
        "sum",
        "total",
        "trim",
        "upper",
        "like",
    }
)

_ALLOWED_TABLE_NAMES = frozenset(
    table.lower() for table in ALLOWED_TABLES
)


class SQLValidationError(ValueError):
    """Raised when a query fails the SQL policy."""


def analytics_authorizer(action, arg1, arg2, database_name, source):
    """Deny database operations unless explicitly permitted."""
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_READ:
        table_name = (arg1 or "").lower()

        approved_table = table_name in _ALLOWED_TABLE_NAMES

        normal_main_read = database_name == "main"

        # SQLite may omit the database name when counting rows
        # without reading a particular column, as with COUNT(*).
        columnless_count_read = (
            database_name is None
            and arg2 == ""
        )

        if approved_table and (
            normal_main_read or columnless_count_read
        ):
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    if action == sqlite3.SQLITE_FUNCTION:
        function_name = (arg2 or "").lower()

        if function_name in ALLOWED_FUNCTIONS:
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    return sqlite3.SQLITE_DENY

def validate_sql(sql, connection):
    """Prepare one query under the restricted connection policy."""
    if not isinstance(sql, str) or not sql.strip():
        raise SQLValidationError("SQL must be a nonempty string.")

    cleaned_sql = sql.strip()

    if len(cleaned_sql) > MAX_SQL_LENGTH:
        raise SQLValidationError("SQL exceeds the permitted length.")

    if "\x00" in cleaned_sql:
        raise SQLValidationError("SQL contains an invalid null character.")

    if not re.match(r"^(SELECT|WITH)\b", cleaned_sql, flags=re.IGNORECASE):
        raise SQLValidationError(
            "Only SELECT queries or nonrecursive WITH queries are allowed."
        )

    try:
        cursor = connection.execute("EXPLAIN " + cleaned_sql)
        cursor.close()
    except sqlite3.Error as error:
        raise SQLValidationError(
            f"SQL failed validation: {error}"
        ) from error

    return cleaned_sql