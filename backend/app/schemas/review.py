from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ReviewItemType = Literal[
    "possible_hallucination",
    "missing_source",
    "source_conflict",
    "duplicate_page",
    "low_confidence",
    "schema_violation",
    "weak_relation",
    "knowledge_gap",
]
ReviewSeverity = Literal["low", "medium", "high", "critical"]
ReviewStatus = Literal["open", "accepted", "rejected", "fixed", "ignored", "merged"]
ReviewAction = Literal["accept", "reject", "fix", "ignore", "merge"]


class ReviewItemCreate(BaseModel):
    page_id: str | None = None
    source_id: str | None = None
    item_type: ReviewItemType
    title: str = Field(min_length=1)
    description: str | None = None
    severity: ReviewSeverity = "medium"
    suggestion: dict | None = None


class ReviewItemAction(BaseModel):
    action: ReviewAction
    comment: str | None = None


class ReviewItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    page_id: str | None
    source_id: str | None
    item_type: str
    title: str
    description: str | None
    severity: str
    status: str
    suggestion: dict | None
    created_at: datetime
    updated_at: datetime
