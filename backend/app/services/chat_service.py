"""Chat & Conversation business logic with strict user-level data isolation."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.data_agent import run_data_agent
from app.database.models import Conversation, Message, QueryLog, User
from app.schemas.chat import AIResponsePayload

logger = logging.getLogger(__name__)


def _derive_title(question: str) -> str:
    cleaned = " ".join(question.strip().split())
    if len(cleaned) <= 52:
        return cleaned
    return cleaned[:49].rstrip() + "..."


async def create_conversation(
    db: AsyncSession, user: User, title: str = "New Conversation"
) -> Conversation:
    conv = Conversation(user_id=user.id, title=title.strip() or "New Conversation")
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def list_user_conversations(
    db: AsyncSession, user: User, search: Optional[str] = None, limit: int = 50
) -> List[Conversation]:
    stmt = select(Conversation).where(Conversation.user_id == user.id)
    if search and search.strip():
        stmt = stmt.where(Conversation.title.ilike(f"%{search.strip()}%"))
    stmt = stmt.order_by(desc(Conversation.updated_at)).limit(limit)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_user_conversation(
    db: AsyncSession, user: User, conversation_id: uuid.UUID, include_messages: bool = True
) -> Conversation:
    stmt = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id,
    )
    if include_messages:
        stmt = stmt.options(selectinload(Conversation.messages))
    res = await db.execute(stmt)
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    return conv


async def rename_user_conversation(
    db: AsyncSession, user: User, conversation_id: uuid.UUID, title: str
) -> Conversation:
    conv = await get_user_conversation(db, user, conversation_id, include_messages=False)
    conv.title = title.strip()
    conv.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(conv)
    return conv


async def delete_user_conversation(
    db: AsyncSession, user: User, conversation_id: uuid.UUID
) -> None:
    conv = await get_user_conversation(db, user, conversation_id, include_messages=False)
    await db.delete(conv)
    await db.commit()


async def send_chat_message(
    db: AsyncSession,
    user: User,
    conversation_id: uuid.UUID,
    content: str,
) -> AIResponsePayload:
    conv = await get_user_conversation(db, user, conversation_id, include_messages=True)

    # Auto-generate title if this is the first message
    is_first_message = len(conv.messages) == 0
    if is_first_message and conv.title in ("New Conversation", "New Chat", ""):
        conv.title = _derive_title(content)

    # Persist user message
    user_msg = Message(
        conversation_id=conv.id,
        user_id=user.id,
        role="user",
        content=content.strip(),
    )
    db.add(user_msg)
    conv.updated_at = datetime.now(timezone.utc)
    await db.commit()

    # Build history context for the Google ADK agent
    history: List[Dict[str, Any]] = [
        {
            "role": m.role,
            "content": m.content,
            "generated_sql": m.generated_sql,
        }
        for m in conv.messages[-8:]
    ]

    try:
        agent_result = await run_data_agent(
            user_id=str(user.id),
            conversation_id=str(conv.id),
            question=content.strip(),
            history=history,
        )
    except Exception as exc:
        logger.exception("Agent execution failed for conversation %s: %s", conv.id, exc)
        err_text = (
            "I encountered an issue while communicating with the local AI model (Ollama / Gemma 4). "
            "Please verify Ollama is running and try again."
        )
        assistant_msg = Message(
            conversation_id=conv.id,
            user_id=user.id,
            role="assistant",
            content=err_text,
            response_type="text",
        )
        db.add(assistant_msg)
        await db.commit()
        await db.refresh(assistant_msg)
        return AIResponsePayload(
            conversation_id=conv.id,
            message_id=assistant_msg.id,
            response_type="text",
            message=err_text,
        )

    # Log SQL execution if a query ran
    if agent_result.get("sql"):
        meta = agent_result.get("metadata") or {}
        qlog = QueryLog(
            user_id=user.id,
            conversation_id=conv.id,
            generated_sql=agent_result["sql"],
            execution_status="success",
            execution_time_ms=meta.get("execution_time_ms"),
            row_count=meta.get("row_count"),
        )
        db.add(qlog)

    # Persist assistant message
    assistant_msg = Message(
        conversation_id=conv.id,
        user_id=user.id,
        role="assistant",
        content=agent_result["message"],
        response_type=agent_result["response_type"],
        generated_sql=agent_result.get("sql"),
        result_data=agent_result.get("data"),
        visualization_config=agent_result.get("visualization"),
        query_metadata=agent_result.get("metadata"),
    )
    db.add(assistant_msg)
    conv.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(assistant_msg)

    return AIResponsePayload(
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        response_type=agent_result["response_type"],
        message=agent_result["message"],
        sql=agent_result.get("sql"),
        data=agent_result.get("data"),
        visualization=agent_result.get("visualization"),
        metadata=agent_result.get("metadata"),
    )
