from uuid import uuid4

from sqlalchemy import Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class MessageCitation(Base):
    __tablename__ = "message_citations"
    __table_args__ = (
        Index("idx_message_citations_message_id", "message_id"),
        Index("idx_message_citations_page_id", "page_id"),
        Index("idx_message_citations_source_id", "source_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    message_id: Mapped[str] = mapped_column(String(36), nullable=False)
    page_id: Mapped[str | None] = mapped_column(String(36))
    source_id: Mapped[str | None] = mapped_column(String(36))
    quote: Mapped[str | None] = mapped_column(Text)
    citation_metadata: Mapped[dict | None] = mapped_column(JSON)
