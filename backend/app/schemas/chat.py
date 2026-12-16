"""Pydantic schemas for Chat, Messages, AI Responses, and Queries."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: Optional[str] = Field(default="New Conversation", max_length=255)


class ConversationUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)


class MessageDTO(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    response_type: Optional[str] = None
    generated_sql: Optional[str] = None
    result_data: Optional[Dict[str, Any]] = None
    visualization_config: Optional[Dict[str, Any]] = None
    query_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationDTO(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailDTO(ConversationDTO):
    messages: List[MessageDTO] = []


class AIResponsePayload(BaseModel):
    conversation_id: uuid.UUID
    message_id: uuid.UUID
    response_type: Literal["text", "table", "chart", "metric", "mixed"]
    message: str
    sql: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    visualization: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class QueryExecuteRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[uuid.UUID] = None
