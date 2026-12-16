"""Database metadata & schema explorer REST API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.database.models import User
from app.database.query_executor import execute_readonly_query
from app.database.schema_inspector import (
    _validate_identifier,
    get_table_columns,
    get_table_relationships,
    list_schemas,
    list_tables,
    refresh_schema_cache,
)

router = APIRouter(prefix="/database", tags=["Database Explorer"])


@router.get("/schemas")
async def get_schemas(_: User = Depends(get_current_user)) -> dict:
    schemas = await list_schemas()
    return {"schemas": schemas}


@router.get("/tables")
async def get_tables(
    schema_name: str = Query("public", description="Target PostgreSQL schema"),
    _: User = Depends(get_current_user),
) -> dict:
    try:
        tables = await list_tables(schema_name=schema_name)
        return {"schema_name": schema_name, "tables": tables}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/tables/{table_name}/columns")
async def get_columns(
    table_name: str,
    schema_name: str = Query("public"),
    _: User = Depends(get_current_user),
) -> dict:
    try:
        columns = await get_table_columns(table_name=table_name, schema_name=schema_name)
        if not columns:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Table '{schema_name}.{table_name}' not found.",
            )
        return {"schema_name": schema_name, "table_name": table_name, "columns": columns}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/tables/{table_name}/relationships")
async def get_relationships(
    table_name: str,
    schema_name: str = Query("public"),
    _: User = Depends(get_current_user),
) -> dict:
    try:
        relationships = await get_table_relationships(
            table_name=table_name, schema_name=schema_name
        )
        return {
            "schema_name": schema_name,
            "table_name": table_name,
            "relationships": relationships,
        }
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/tables/{table_name}/sample")
async def get_sample_records(
    table_name: str,
    schema_name: str = Query("public"),
    limit: int = Query(20, ge=1, le=100),
    _: User = Depends(get_current_user),
) -> dict:
    try:
        _validate_identifier(schema_name, "schema")
        _validate_identifier(table_name, "table")
        sql = f'SELECT * FROM "{schema_name}"."{table_name}" LIMIT {limit}'
        return await execute_readonly_query(sql, max_rows=limit)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to sample records from '{schema_name}.{table_name}'.",
        )


@router.post("/refresh-schema")
async def refresh_schema(_: User = Depends(get_current_user)) -> dict:
    result = await refresh_schema_cache()
    return {"message": "Schema cache refreshed", **result}
