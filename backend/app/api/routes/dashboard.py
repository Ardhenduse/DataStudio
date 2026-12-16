"""Dashboard summary and recent activity endpoints (isolated per authenticated user)."""

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.connection import get_db
from app.database.models import Conversation, Message, QueryLog, User
from app.database.schema_inspector import list_schemas, list_tables
from app.services.ollama_health import check_ollama_health

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    conv_count = (
        await db.execute(
            select(func.count(Conversation.id)).where(Conversation.user_id == current_user.id)
        )
    ).scalar_one()

    msg_count = (
        await db.execute(
            select(func.count(Message.id)).where(Message.user_id == current_user.id)
        )
    ).scalar_one()

    query_count = (
        await db.execute(
            select(func.count(QueryLog.id)).where(QueryLog.user_id == current_user.id)
        )
    ).scalar_one()

    avg_exec_ms = (
        await db.execute(
            select(func.avg(QueryLog.execution_time_ms)).where(
                QueryLog.user_id == current_user.id,
                QueryLog.execution_status == "success",
            )
        )
    ).scalar_one()

    schemas = await list_schemas()
    total_tables = 0
    for s in schemas:
        tbls = await list_tables(s)
        total_tables += len(tbls)

    ollama = await check_ollama_health()

    return {
        "total_conversations": int(conv_count or 0),
        "total_messages": int(msg_count or 0),
        "total_queries": int(query_count or 0),
        "avg_execution_time_ms": round(float(avg_exec_ms or 0), 1),
        "database_schemas": len(schemas),
        "database_tables": total_tables,
        "ollama_status": ollama["status"],
        "ollama_model": ollama["configured_model"],
    }


@router.get("/recent-activity")
async def get_recent_activity(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    convs_res = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(desc(Conversation.updated_at))
        .limit(5)
    )
    recent_conversations = [
        {
            "id": str(c.id),
            "title": c.title,
            "updated_at": c.updated_at.isoformat(),
        }
        for c in convs_res.scalars().all()
    ]

    logs_res = await db.execute(
        select(QueryLog)
        .where(QueryLog.user_id == current_user.id)
        .order_by(desc(QueryLog.created_at))
        .limit(8)
    )
    recent_queries = [
        {
            "id": str(q.id),
            "generated_sql": q.generated_sql,
            "execution_status": q.execution_status,
            "execution_time_ms": q.execution_time_ms,
            "row_count": q.row_count,
            "created_at": q.created_at.isoformat(),
        }
        for q in logs_res.scalars().all()
    ]

    return {
        "recent_conversations": recent_conversations,
        "recent_queries": recent_queries,
    }
