from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Float, Index, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class GraphEdge(Base):
    __tablename__ = "graph_edges"
    __table_args__ = (
        Index("idx_graph_edges_project_id", "project_id"),
        Index("idx_graph_edges_source_node_id", "source_node_id"),
        Index("idx_graph_edges_target_node_id", "target_node_id"),
        Index("idx_graph_edges_pair", "project_id", "source_node_id", "target_node_id", unique=True),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_node_id: Mapped[str] = mapped_column(String(36), nullable=False)
    target_node_id: Mapped[str] = mapped_column(String(36), nullable=False)
    edge_type: Mapped[str] = mapped_column(String(50), nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    signals: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
