import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.chat import (
    ChatMessageRequest,
    ChatResponse,
    ConversationCreate,
    ConversationRead,
)
from app.services.chat_service import ChatService, serialize_conversation

router = APIRouter()


@router.post("/projects/{project_id}/conversations", response_model=ConversationRead, status_code=201)
def create_conversation(
    project_id: str,
    data: ConversationCreate,
    db: Session = Depends(get_db),
) -> ConversationRead:
    conversation = ChatService(db).create_conversation(project_id, data)
    return serialize_conversation(conversation)


@router.get("/projects/{project_id}/conversations", response_model=list[ConversationRead])
def list_conversations(project_id: str, db: Session = Depends(get_db)) -> list[ConversationRead]:
    service = ChatService(db)
    return [serialize_conversation(conversation) for conversation in service.list_conversations(project_id)]


@router.get("/conversations/{conversation_id}", response_model=ConversationRead)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)) -> ConversationRead:
    return ChatService(db).get_conversation_read(conversation_id)


@router.post("/conversations/{conversation_id}/messages", response_model=ChatResponse)
def ask_conversation(
    conversation_id: str,
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
) -> ChatResponse:
    return ChatService(db).ask(conversation_id, content=request.content, limit=request.limit)


@router.post("/conversations/{conversation_id}/messages/stream")
def stream_conversation_message(
    conversation_id: str,
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    response = ChatService(db).ask(conversation_id, content=request.content, limit=request.limit)
    message_id = response.assistant_message.id
    content = response.assistant_message.content

    def event_stream():
        for token in split_stream_tokens(content):
            yield f"event: token\ndata: {json.dumps({'text': token}, ensure_ascii=False)}\n\n"
        yield f"event: done\ndata: {json.dumps({'message_id': message_id}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def split_stream_tokens(content: str) -> list[str]:
    tokens: list[str] = []
    current = ""
    for char in content:
        current += char
        if char.isspace() or len(current) >= 8:
            tokens.append(current)
            current = ""
    if current:
        tokens.append(current)
    return tokens
