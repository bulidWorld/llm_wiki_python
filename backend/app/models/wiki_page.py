from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class WikiPage(Base):
    __tablename__ = "wiki_pages"
    __table_args__ = (
        Index("idx_wiki_pages_project_id", "project_id"),
        Index("idx_wiki_pages_project_path", "project_id", "path", unique=True),
        Index("idx_wiki_pages_project_type", "project_id", "page_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    path: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    page_type: Mapped[str] = mapped_column(String(50), nullable=False)
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    frontmatter: Mapped[dict | None] = mapped_column(JSON)
    source_ids: Mapped[list[str] | None] = mapped_column(JSON)
    content_hash: Mapped[str | None] = mapped_column(String(128))
    created_by: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

