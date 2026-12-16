"""Chat and conversation REST + SSE streaming endpoints."""

import asyncio
import json
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.connection import get_db
from app.database.models import User
from app.schemas.chat import (
    AIResponsePayload,
    ChatMessageCreate,
    ConversationCreate,
    ConversationDTO,
    ConversationDetailDTO,
    ConversationUpdate,
)
from app.services.chat_service import (
    create_conversation,
    delete_user_conversation,
    get_user_conversation,
    list_user_conversations,
    rename_user_conversation,
    send_chat_message,
)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=ConversationDTO, status_code=status.HTTP_201_CREATED)
async def create_chat(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationDTO:
    conv = await create_conversation(db, current_user, title=payload.title or "New Conversation")
    return ConversationDTO.model_validate(conv)


@router.get("", response_model=List[ConversationDTO])
async def list_chats(
    search: Optional[str] = Query(None, description="Search conversation titles"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[ConversationDTO]:
    convs = await list_user_conversations(db, current_user, search=search)
    return [ConversationDTO.model_validate(c) for c in convs]


@router.get("/{conversation_id}", response_model=ConversationDetailDTO)
async def get_chat(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationDetailDTO:
    conv = await get_user_conversation(db, current_user, conversation_id, include_messages=True)
    return ConversationDetailDTO.model_validate(conv)


@router.patch("/{conversation_id}", response_model=ConversationDTO)
async def rename_chat(
    conversation_id: uuid.UUID,
    payload: ConversationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationDTO:
    conv = await rename_user_conversation(db, current_user, conversation_id, payload.title)
    return ConversationDTO.model_validate(conv)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await delete_user_conversation(db, current_user, conversation_id)


@router.post("/{conversation_id}/messages", response_model=AIResponsePayload)
async def post_message(
    conversation_id: uuid.UUID,
    payload: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIResponsePayload:
    return await send_chat_message(db, current_user, conversation_id, payload.content)


@router.post("/{conversation_id}/messages/stream")
async def post_message_stream(
    conversation_id: uuid.UUID,
    payload: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Stream SSE progress events while the Google ADK agent analyzes the database."""

    async def event_generator():
        yield f"event: status\ndata: {json.dumps({'stage': 'analyzing', 'message': 'Inspecting schema and planning query with Gemma 4...'})}\n\n"
        task = asyncio.create_task(
            send_chat_message(db, current_user, conversation_id, payload.content)
        )
        stages = [
            "Discovering tables and relationships...",
            "Generating and validating PostgreSQL query...",
            "Executing read-only query and preparing visualization...",
        ]
        idx = 0
        try:
            while not task.done():
                done, _ = await asyncio.wait({task}, timeout=5.0)
                if not done:
                    msg = stages[min(idx, len(stages) - 1)]
                    idx += 1
                    yield f"event: status\ndata: {json.dumps({'stage': 'working', 'message': msg})}\n\n"
            result = await task
            yield f"event: result\ndata: {result.model_dump_json()}\n\n"
            yield f"event: done\ndata: {json.dumps({'status': 'complete'})}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
