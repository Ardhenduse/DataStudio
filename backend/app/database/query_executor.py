"""Read-only PostgreSQL query executor with timeout, row limits, and JSON serialization."""

import datetime
import decimal
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.database.connection import get_readonly_pool
from app.database.schema_inspector import get_mixed_case_identifier_map
from app.database.sql_validator import SQLValidationError, validate_and_prepare_sql

logger = logging.getLogger(__name__)
settings = get_settings()


def _serialize_value(val: Any) -> Any:
    if val is None or isinstance(val, (str, int, float, bool)):
        return val
    if isinstance(val, decimal.Decimal):
        return float(val)
    if isinstance(val, (datetime.datetime, datetime.date, datetime.time)):
        return val.isoformat()
    if isinstance(val, uuid.UUID):
        return str(val)
    if isinstance(val, (bytes, bytearray)):
        return val.decode("utf-8", errors="replace")
    if isinstance(val, (list, dict)):
        return val
    return str(val)


async def execute_readonly_query(
    sql: str, max_rows: Optional[int] = None
) -> Dict[str, Any]:
    """
    Validate and execute a read-only SELECT query against PostgreSQL.
    Never exposes raw credentials or internal stack traces.
    """
    row_cap = max_rows or settings.MAX_QUERY_ROWS
    ident_map = get_mixed_case_identifier_map()
    validated_sql = validate_and_prepare_sql(sql, max_rows=row_cap, identifier_map=ident_map)

    pool = await get_readonly_pool()
    start = time.perf_counter()

    async with pool.acquire() as conn:
        async with conn.transaction(readonly=True):
            await conn.execute(f"SET LOCAL statement_timeout = '{settings.QUERY_TIMEOUT_MS}'")
            records = await conn.fetch(validated_sql)

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    if not records:
        return {
            "sql": validated_sql,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "execution_time_ms": elapsed_ms,
            "truncated": False,
        }

    columns = list(records[0].keys())
    rows: List[List[Any]] = [
        [_serialize_value(record[col]) for col in columns] for record in records
    ]

    return {
        "sql": validated_sql,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "execution_time_ms": elapsed_ms,
        "truncated": len(rows) >= row_cap,
    }


__all__ = ["execute_readonly_query", "SQLValidationError"]
