"""Google ADK FunctionTools for safe PostgreSQL schema inspection and read-only SQL execution."""

import logging
from typing import Any, Dict

import asyncpg
from google.adk.tools import ToolContext
from sqlalchemy.exc import InterfaceError, OperationalError

from app.core.config import get_settings
from app.database.query_executor import SQLValidationError, execute_readonly_query
from app.database.schema_inspector import (
    _validate_identifier,
    get_table_columns,
    get_table_relationships,
    list_schemas,
    list_tables,
)

logger = logging.getLogger(__name__)
settings = get_settings()

DATASOURCE_ERROR_MSG = (
    "Data source is not working. Please check the business database configuration in .env."
)


def _is_db_connection_error(exc: BaseException) -> bool:
    """Return True when an exception indicates the business DB is unreachable or misconfigured."""
    cur: BaseException | None = exc
    while cur is not None:
        if isinstance(
            cur,
            (
                OSError,
                TimeoutError,
                ConnectionError,
                OperationalError,
                InterfaceError,
                asyncpg.PostgresConnectionError,
                asyncpg.InvalidCatalogNameError,
                asyncpg.InvalidPasswordError,
                asyncpg.CannotConnectNowError,
            ),
        ):
            return True
        msg = str(cur).lower()
        if any(
            marker in msg
            for marker in (
                "connection refused",
                "could not connect",
                "password authentication failed",
                "getaddrinfo failed",
                "name or service not known",
                "the database system is starting up",
            )
        ) or ("database " in msg and "does not exist" in msg):
            return True
        cur = cur.__cause__ or cur.__context__
    return False


def _extract_system_error(exc: BaseException) -> str:
    """Extract the concise root system error message without exposing credentials."""
    root: BaseException = exc
    while root.__cause__ is not None:
        root = root.__cause__
    msg = str(root).strip() or type(root).__name__
    return msg.splitlines()[0]


def _datasource_error_response(exc: BaseException) -> Dict[str, Any]:
    sys_err = _extract_system_error(exc)
    return {
        "status": "datasource_error",
        "error": f"{DATASOURCE_ERROR_MSG} System error: {sys_err}",
        "system_error": sys_err,
        "hint": (
            "Do not retry SQL queries. Inform the user that the data source is not working "
            "and include the system_error."
        ),
    }


async def get_database_schemas() -> Dict[str, Any]:
    """List available PostgreSQL schemas that can be queried."""
    try:
        schemas = await list_schemas()
        return {"status": "success", "schemas": schemas}
    except Exception as exc:
        logger.error("get_database_schemas failed: %s", exc)
        if _is_db_connection_error(exc):
            return _datasource_error_response(exc)
        return {
            "status": "error",
            "error": "Failed to list database schemas.",
            "system_error": _extract_system_error(exc),
        }


async def get_tables(schema_name: str = "public") -> Dict[str, Any]:
    """List all tables and views in the given PostgreSQL schema with row estimates."""
    try:
        tables = await list_tables(schema_name=schema_name)
        return {"status": "success", "schema": schema_name, "tables": tables}
    except Exception as exc:
        logger.error("get_tables failed: %s", exc)
        if _is_db_connection_error(exc):
            return _datasource_error_response(exc)
        return {
            "status": "error",
            "error": f"Failed to list tables in schema '{schema_name}'.",
            "system_error": _extract_system_error(exc),
        }


async def get_table_schema(table_name: str, schema_name: str = "public") -> Dict[str, Any]:
    """Inspect columns, data types, nullability, primary keys, and foreign keys for a table."""
    try:
        columns = await get_table_columns(table_name=table_name, schema_name=schema_name)
        if not columns:
            return {"status": "error", "error": f"Table '{schema_name}.{table_name}' not found."}
        return {
            "status": "success",
            "schema": schema_name,
            "table": table_name,
            "columns": columns,
        }
    except Exception as exc:
        logger.error("get_table_schema failed: %s", exc)
        if _is_db_connection_error(exc):
            return _datasource_error_response(exc)
        return {
            "status": "error",
            "error": f"Failed to inspect '{schema_name}.{table_name}'.",
            "system_error": _extract_system_error(exc),
        }


async def get_table_relationships_tool(
    table_name: str, schema_name: str = "public"
) -> Dict[str, Any]:
    """Get incoming and outgoing foreign key relationships for a PostgreSQL table."""
    try:
        rels = await get_table_relationships(table_name=table_name, schema_name=schema_name)
        return {
            "status": "success",
            "schema": schema_name,
            "table": table_name,
            "relationships": rels,
        }
    except Exception as exc:
        logger.error("get_table_relationships failed: %s", exc)
        if _is_db_connection_error(exc):
            return _datasource_error_response(exc)
        return {
            "status": "error",
            "error": f"Failed to inspect relationships for '{table_name}'.",
            "system_error": _extract_system_error(exc),
        }


async def get_sample_records(
    table_name: str, schema_name: str = "public", limit: int = 5
) -> Dict[str, Any]:
    """Retrieve a small number of sample rows (1 to 10) from a table to understand values."""
    try:
        _validate_identifier(schema_name, "schema")
        _validate_identifier(table_name, "table")
        safe_limit = max(1, min(limit, 10))
        sql = f'SELECT * FROM "{schema_name}"."{table_name}" LIMIT {safe_limit}'
        res = await execute_readonly_query(sql, max_rows=safe_limit)
        return {
            "status": "success",
            "columns": res["columns"],
            "rows": res["rows"],
            "row_count": res["row_count"],
        }
    except Exception as exc:
        logger.error("get_sample_records failed: %s", exc)
        if _is_db_connection_error(exc):
            return _datasource_error_response(exc)
        return {
            "status": "error",
            "error": f"Failed to sample '{schema_name}.{table_name}'.",
            "system_error": _extract_system_error(exc),
        }


async def execute_readonly_sql(sql: str, tool_context: ToolContext) -> Dict[str, Any]:
    """
    Validate and execute a read-only PostgreSQL SELECT query.
    Returns columns, rows (capped for LLM context), row_count, and execution_time_ms.
    Stores the full capped result in tool_context.state for frontend rendering.
    """
    attempts = int(tool_context.state.get("sql_attempts", 0)) + 1
    tool_context.state["sql_attempts"] = attempts

    if attempts > settings.MAX_SQL_RETRIES + 2:
        return {
            "status": "error",
            "error": "Maximum SQL retry limit reached. Summarize the issue clearly for the user.",
        }

    try:
        result = await execute_readonly_query(sql)
        tool_context.state["last_sql"] = result["sql"]
        tool_context.state["last_query_result"] = {
            "columns": result["columns"],
            "rows": result["rows"],
        }
        tool_context.state["last_query_metadata"] = {
            "row_count": result["row_count"],
            "execution_time_ms": result["execution_time_ms"],
            "truncated": result["truncated"],
        }
        # Return a compact preview to the LLM so context stays small
        preview_rows = result["rows"][:25]
        return {
            "status": "success",
            "executed_sql": result["sql"],
            "columns": result["columns"],
            "preview_rows": preview_rows,
            "row_count": result["row_count"],
            "execution_time_ms": result["execution_time_ms"],
            "truncated_for_llm": result["row_count"] > 25,
        }
    except SQLValidationError as exc:
        logger.warning("SQL validation rejected query: %s | sql=%s", exc, sql)
        tool_context.state["last_sql_error"] = str(exc)
        return {
            "status": "validation_error",
            "error": str(exc),
            "hint": "Rewrite the query as a single valid PostgreSQL SELECT statement using only allowed tables.",
        }
    except Exception as exc:
        if _is_db_connection_error(exc):
            logger.error("Business database connection error during SQL execution: %s", exc)
            resp = _datasource_error_response(exc)
            tool_context.state["last_sql_error"] = resp["error"]
            return resp
        err_msg = _extract_system_error(exc)
        logger.warning("SQL execution error: %s | sql=%s", err_msg, sql)
        tool_context.state["last_sql_error"] = err_msg
        return {
            "status": "execution_error",
            "error": err_msg,
            "system_error": err_msg,
            "hint": "Check table/column names and PostgreSQL syntax, then retry.",
        }
