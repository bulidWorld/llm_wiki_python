from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.task import TaskRead


class WikiPageBase(BaseModel):
    path: str = Field(min_length=1)
    title: str = Field(min_length=1)
    page_type: str = "note"
    content_md: str
    frontmatter: dict | None = None
    source_ids: list[str] = Field(default_factory=list)


class WikiPageCreate(WikiPageBase):
    pass


class WikiPageUpdate(BaseModel):
    path: str | None = Field(default=None, min_length=1)
    title: str | None = Field(default=None, min_length=1)
    page_type: str | None = None
    content_md: str | None = None
    frontmatter: dict | None = None
    source_ids: list[str] | None = None


class WikiPageRead(WikiPageBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    content_hash: str | None
    created_by: str | None
    created_at: datetime
    updated_at: datetime


class WikiPageTaskRead(BaseModel):
    page: WikiPageRead
    task: TaskRead


class WikiPageVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    page_id: str
    version_number: int
    title: str
    path: str
    page_type: str
    content_md: str
    frontmatter: dict | None
    source_ids: list[str] | None
    content_hash: str | None
    change_reason: str | None
    created_by: str | None
    created_at: datetime
