"""Automatic PostgreSQL schema discovery with TTL caching."""

import logging
import re
import time
from typing import Any, Dict, List, Optional

from sqlalchemy import text

from app.core.config import get_settings
from app.database.connection import business_engine

logger = logging.getLogger(__name__)
settings = get_settings()

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class SchemaCache:
    def __init__(self) -> None:
        self._schemas: Optional[List[str]] = None
        self._tables: Dict[str, List[Dict[str, Any]]] = {}
        self._columns: Dict[str, List[Dict[str, Any]]] = {}
        self._relationships: Dict[str, List[Dict[str, Any]]] = {}
        self._compact_prompt: Optional[str] = None
        self._initialized: bool = False

    def is_expired(self) -> bool:
        # Persistent until explicitly refreshed via POST /api/database/refresh-schema
        return False

    def invalidate(self) -> None:
        self._schemas = None
        self._tables.clear()
        self._columns.clear()
        self._relationships.clear()
        self._compact_prompt = None
        self._initialized = False


_cache = SchemaCache()


def _validate_identifier(name: str, kind: str = "identifier") -> str:
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid {kind}: {name}")
    return name


async def list_schemas(force_refresh: bool = False) -> List[str]:
    if force_refresh or _cache.is_expired():
        _cache.invalidate()

    if _cache._schemas is not None:
        return _cache._schemas

    allowed = settings.allowed_schemas_list
    async with business_engine.connect() as conn:
        result = await conn.execute(
            text(
                """
                SELECT schema_name
                FROM information_schema.schemata
                WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast', :app_schema)
                ORDER BY schema_name
                """
            ),
            {"app_schema": settings.APP_DB_SCHEMA},
        )
        all_schemas = [row[0] for row in result.fetchall()]

    schemas = [s for s in all_schemas if s in allowed] if allowed else all_schemas
    _cache._schemas = schemas
    _cache._last_refresh = time.monotonic()
    return schemas


async def list_tables(schema_name: str = "public", force_refresh: bool = False) -> List[Dict[str, Any]]:
    _validate_identifier(schema_name, "schema")
    if force_refresh or _cache.is_expired():
        _cache.invalidate()

    if schema_name in _cache._tables:
        return _cache._tables[schema_name]

    allowed = settings.allowed_schemas_list
    if allowed and schema_name not in allowed:
        raise ValueError(f"Schema '{schema_name}' is not permitted.")

    async with business_engine.connect() as conn:
        result = await conn.execute(
            text(
                """
                SELECT
                    t.table_schema,
                    t.table_name,
                    t.table_type,
                    COALESCE(c.reltuples::bigint, 0) AS row_estimate
                FROM information_schema.tables t
                LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = t.table_schema
                LEFT JOIN pg_catalog.pg_class c ON c.relnamespace = n.oid AND c.relname = t.table_name
                WHERE t.table_schema = :schema_name
                  AND t.table_type IN ('BASE TABLE', 'VIEW')
                ORDER BY t.table_name
                """
            ),
            {"schema_name": schema_name},
        )
        tables = [
            {
                "schema_name": row[0],
                "table_name": row[1],
                "table_type": row[2],
                "row_estimate": max(0, int(row[3] or 0)),
            }
            for row in result.fetchall()
        ]

    _cache._tables[schema_name] = tables
    _cache._last_refresh = time.monotonic()
    return tables


async def get_table_columns(
    table_name: str, schema_name: str = "public", force_refresh: bool = False
) -> List[Dict[str, Any]]:
    _validate_identifier(schema_name, "schema")
    _validate_identifier(table_name, "table")
    cache_key = f"{schema_name}.{table_name}"

    if force_refresh or _cache.is_expired():
        _cache.invalidate()

    if cache_key in _cache._columns:
        return _cache._columns[cache_key]

    async with business_engine.connect() as conn:
        cols_res = await conn.execute(
            text(
                """
                SELECT
                    c.column_name,
                    c.data_type,
                    c.is_nullable,
                    c.column_default
                FROM information_schema.columns c
                WHERE c.table_schema = :schema_name AND c.table_name = :table_name
                ORDER BY c.ordinal_position
                """
            ),
            {"schema_name": schema_name, "table_name": table_name},
        )
        raw_cols = cols_res.fetchall()

        pk_res = await conn.execute(
            text(
                """
                SELECT kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                  AND tc.table_schema = :schema_name
                  AND tc.table_name = :table_name
                """
            ),
            {"schema_name": schema_name, "table_name": table_name},
        )
        pk_cols = {row[0] for row in pk_res.fetchall()}

        fk_res = await conn.execute(
            text(
                """
                SELECT
                    kcu.column_name,
                    ccu.table_schema AS referenced_schema,
                    ccu.table_name AS referenced_table,
                    ccu.column_name AS referenced_column
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON ccu.constraint_name = tc.constraint_name
                 AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND tc.table_schema = :schema_name
                  AND tc.table_name = :table_name
                """
            ),
            {"schema_name": schema_name, "table_name": table_name},
        )
        fk_map = {
            row[0]: {
                "referenced_schema": row[1],
                "referenced_table": row[2],
                "referenced_column": row[3],
            }
            for row in fk_res.fetchall()
        }

    columns = [
        {
            "column_name": col[0],
            "data_type": col[1],
            "is_nullable": col[2] == "YES",
            "column_default": col[3],
            "is_primary_key": col[0] in pk_cols,
            "foreign_key": fk_map.get(col[0]),
        }
        for col in raw_cols
    ]
    _cache._columns[cache_key] = columns
    _cache._last_refresh = time.monotonic()
    return columns


async def get_table_relationships(
    table_name: str, schema_name: str = "public"
) -> List[Dict[str, Any]]:
    _validate_identifier(schema_name, "schema")
    _validate_identifier(table_name, "table")
    cache_key = f"{schema_name}.{table_name}"
    if not _cache.is_expired() and cache_key in _cache._relationships:
        return _cache._relationships[cache_key]

    async with business_engine.connect() as conn:
        res = await conn.execute(
            text(
                """
                SELECT
                    tc.table_schema AS source_schema,
                    tc.table_name AS source_table,
                    kcu.column_name AS source_column,
                    ccu.table_schema AS target_schema,
                    ccu.table_name AS target_table,
                    ccu.column_name AS target_column,
                    tc.constraint_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON ccu.constraint_name = tc.constraint_name
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND (
                    (tc.table_schema = :schema_name AND tc.table_name = :table_name)
                    OR (ccu.table_schema = :schema_name AND ccu.table_name = :table_name)
                  )
                ORDER BY tc.table_name, kcu.column_name
                """
            ),
            {"schema_name": schema_name, "table_name": table_name},
        )
        rels = [
            {
                "source_schema": r[0],
                "source_table": r[1],
                "source_column": r[2],
                "target_schema": r[3],
                "target_table": r[4],
                "target_column": r[5],
                "constraint_name": r[6],
            }
            for r in res.fetchall()
        ]
    _cache._relationships[cache_key] = rels
    return rels


async def get_compact_schema_prompt(force_refresh: bool = False) -> str:
    """
    Build and cache the compact PostgreSQL schema prompt once in memory.
    Reused across all chat sessions until `refresh_schema_cache()` is called.
    """
    if force_refresh:
        _cache.invalidate()
    if _cache._compact_prompt is not None:
        return _cache._compact_prompt

    schemas = await list_schemas()
    lines: List[str] = ["Available PostgreSQL Schema:"]
    for schema in schemas:
        tables = await list_tables(schema)
        for tbl in tables[:30]:
            tname = tbl["table_name"]
            cols = await get_table_columns(tname, schema)
            col_parts = []
            for c in cols:
                tag = ""
                if c.get("is_primary_key"):
                    tag = " PK"
                elif c.get("foreign_key"):
                    fk = c["foreign_key"]
                    tag = f" -> {fk['referenced_table']}.{fk['referenced_column']}"
                col_parts.append(f"{c['column_name']} ({c['data_type']}{tag})")
            lines.append(f"- {schema}.{tname}: {', '.join(col_parts)}")

    _cache._compact_prompt = "\n".join(lines)
    _cache._initialized = True
    return _cache._compact_prompt


def get_mixed_case_identifier_map() -> Dict[str, str]:
    """Return a lowercase -> exact-case mapping for any mixed-case tables/columns in cache."""
    mapping: Dict[str, str] = {}
    for tables in _cache._tables.values():
        for t in tables:
            tname = t["table_name"]
            if tname != tname.lower():
                mapping[tname.lower()] = tname
    for cols in _cache._columns.values():
        for c in cols:
            cname = c["column_name"]
            if cname != cname.lower():
                mapping[cname.lower()] = cname
    return mapping


async def refresh_schema_cache() -> Dict[str, Any]:
    _cache.invalidate()
    schemas = await list_schemas(force_refresh=True)
    total_tables = 0
    for s in schemas:
        tbls = await list_tables(s, force_refresh=True)
        total_tables += len(tbls)
    await get_compact_schema_prompt(force_refresh=False)
    return {"schemas": schemas, "table_count": total_tables}
