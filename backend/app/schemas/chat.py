from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ChatMessageRequest(BaseModel):
    content: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=10)


class MessageCitationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    message_id: str
    page_id: str | None
    source_id: str | None
    quote: str | None
    citation_metadata: dict | None


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: str
    content: str
    message_metadata: dict | None
    created_at: datetime
    citations: list[MessageCitationRead] = Field(default_factory=list)


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[MessageRead] = Field(default_factory=list)


class ChatResponse(BaseModel):
    conversation: ConversationRead
    user_message: MessageRead
    assistant_message: MessageRead
