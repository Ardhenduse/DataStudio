"""Direct read-only SQL execution & query log inspection routes."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.connection import get_db
from app.database.models import QueryLog, User
from app.database.query_executor import SQLValidationError, execute_readonly_query
from app.schemas.chat import QueryExecuteRequest

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("/execute")
async def execute_sql(
    payload: QueryExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        result = await execute_readonly_query(payload.sql)
        qlog = QueryLog(
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
            generated_sql=result["sql"],
            execution_status="success",
            execution_time_ms=result["execution_time_ms"],
            row_count=result["row_count"],
        )
        db.add(qlog)
        await db.commit()
        await db.refresh(qlog)
        return {"query_id": str(qlog.id), **result}
    except SQLValidationError as exc:
        qlog = QueryLog(
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
            generated_sql=payload.sql,
            execution_status="validation_error",
            error_message=str(exc),
        )
        db.add(qlog)
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        err = str(exc).split("\n")[0]
        qlog = QueryLog(
            user_id=current_user.id,
            conversation_id=payload.conversation_id,
            generated_sql=payload.sql,
            execution_status="execution_error",
            error_message=err,
        )
        db.add(qlog)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query execution failed. Please check SQL syntax and table/column names.",
        )


@router.get("/{query_id}")
async def get_query_log(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await db.execute(
        select(QueryLog).where(QueryLog.id == query_id, QueryLog.user_id == current_user.id)
    )
    qlog = res.scalar_one_or_none()
    if not qlog:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Query log not found.")
    return {
        "id": str(qlog.id),
        "conversation_id": str(qlog.conversation_id) if qlog.conversation_id else None,
        "generated_sql": qlog.generated_sql,
        "execution_status": qlog.execution_status,
        "execution_time_ms": qlog.execution_time_ms,
        "row_count": qlog.row_count,
        "error_message": qlog.error_message,
        "created_at": qlog.created_at.isoformat(),
    }
