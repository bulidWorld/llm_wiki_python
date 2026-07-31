from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.message_citation import MessageCitation
from app.schemas.chat import (
    ChatResponse,
    ConversationCreate,
    ConversationRead,
    MessageCitationRead,
    MessageRead,
)
from app.services.claude_service import ClaudeService
from app.services.context_builder import ContextBuilder, ContextItem
from app.services.operation_log_service import OperationLogService
from app.services.project_service import ProjectService


class ChatService:
    def __init__(self, db: Session, claude: ClaudeService | None = None) -> None:
        self.db = db
        self.logs = OperationLogService(db)
        self.context = ContextBuilder(db)
        self.claude = claude or ClaudeService()

    def create_conversation(self, project_id: str, data: ConversationCreate) -> Conversation:
        ProjectService(self.db).get_project(project_id)
        conversation = Conversation(
            project_id=project_id,
            title=(data.title or "新会话").strip() or "新会话",
        )
        self.db.add(conversation)
        self.db.flush()
        self.logs.record(
            action="chat.conversation.create",
            target_type="conversation",
            target_id=conversation.id,
            project_id=project_id,
            detail={"title": conversation.title},
        )
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def list_conversations(self, project_id: str) -> list[Conversation]:
        ProjectService(self.db).get_project(project_id)
        stmt = (
            select(Conversation)
            .where(Conversation.project_id == project_id)
            .order_by(Conversation.updated_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_conversation(self, conversation_id: str) -> Conversation:
        conversation = self.db.get(Conversation, conversation_id)
        if conversation is None:
            raise AppError(
                code="CONVERSATION_NOT_FOUND",
                message="会话不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"conversation_id": conversation_id},
            )
        return conversation

    def get_conversation_read(self, conversation_id: str) -> ConversationRead:
        conversation = self.get_conversation(conversation_id)
        return serialize_conversation(conversation, self.list_messages(conversation_id))

    def list_messages(self, conversation_id: str) -> list[MessageRead]:
        self.get_conversation(conversation_id)
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        messages = list(self.db.scalars(stmt).all())
        if not messages:
            return []

        citations_by_message = self._citations_by_message({message.id for message in messages})
        return [
            serialize_message(message, citations_by_message.get(message.id, []))
            for message in messages
        ]

    def ask(self, conversation_id: str, *, content: str, limit: int = 5) -> ChatResponse:
        conversation = self.get_conversation(conversation_id)
        question = content.strip()
        if not question:
            raise AppError(
                code="EMPTY_CHAT_MESSAGE",
                message="消息内容不能为空",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if conversation.title in {None, "", "新会话"}:
            conversation.title = question[:80]

        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=question,
            message_metadata={},
        )
        self.db.add(user_message)
        self.db.flush()

        context_items = self.context.build(conversation.project_id, question, limit=limit)
        answer, answer_metadata = self._answer(question, context_items)
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=answer,
            message_metadata={
                "context_count": len(context_items),
                **answer_metadata,
            },
        )
        self.db.add(assistant_message)
        self.db.flush()

        citations = []
        for item in context_items:
            citation = MessageCitation(
                message_id=assistant_message.id,
                page_id=item.page_id,
                source_id=item.source_id,
                quote=item.quote,
                citation_metadata={
                    "title": item.title,
                    "path": item.path,
                    "score": item.score,
                    "page_type": item.page_type,
                },
            )
            self.db.add(citation)
            citations.append(citation)

        self.logs.record(
            action="chat.message.ask",
            target_type="conversation",
            target_id=conversation.id,
            project_id=conversation.project_id,
            detail={"citations": len(citations)},
        )
        self.db.commit()
        self.db.refresh(conversation)
        self.db.refresh(user_message)
        self.db.refresh(assistant_message)
        for citation in citations:
            self.db.refresh(citation)

        return ChatResponse(
            conversation=serialize_conversation(conversation, self.list_messages(conversation.id)),
            user_message=serialize_message(user_message, []),
            assistant_message=serialize_message(assistant_message, citations),
        )

    def _answer(self, question: str, context_items: list[ContextItem]) -> tuple[str, dict]:
        if self.claude.enabled and context_items:
            result = self.claude.answer(question, context_items)
            return result.content, {
                "mode": "claude_retrieval_answer",
                "model": result.model,
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
            }
        return build_answer(question, context_items), {"mode": "deterministic_retrieval_answer"}

    def _citations_by_message(self, message_ids: set[str]) -> dict[str, list[MessageCitation]]:
        if not message_ids:
            return {}
        stmt = select(MessageCitation).where(MessageCitation.message_id.in_(message_ids))
        citations_by_message: dict[str, list[MessageCitation]] = {}
        for citation in self.db.scalars(stmt).all():
            citations_by_message.setdefault(citation.message_id, []).append(citation)
        return citations_by_message


def serialize_conversation(
    conversation: Conversation,
    messages: list[MessageRead] | None = None,
) -> ConversationRead:
    payload = ConversationRead.model_validate(conversation)
    payload.messages = messages or []
    return payload


def serialize_message(
    message: Message,
    citations: list[MessageCitation],
) -> MessageRead:
    payload = MessageRead.model_validate(message)
    payload.citations = [MessageCitationRead.model_validate(citation) for citation in citations]
    return payload


def build_answer(question: str, context_items: list[ContextItem]) -> str:
    if not context_items:
        return (
            f"我没有在当前知识库中检索到足够相关的内容来回答“{question}”。"
            "可以先补充或生成相关 Wiki 页面，再重新提问。"
        )

    lines = [f"基于当前知识库，关于“{question}”可以参考："]
    for index, item in enumerate(context_items, start=1):
        lines.append(f"{index}. {item.title}：{item.quote}")
    lines.append("以上回答仅使用已检索到的 Wiki 上下文生成，引用见下方来源。")
    return "\n".join(lines)
