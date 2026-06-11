from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    purpose: str | None = None
    schema_text: str | None = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    purpose: str | None = None
    schema_text: str | None = None


class ProjectStats(BaseModel):
    sources_count: int = 0
    wiki_pages_count: int = 0
    running_tasks_count: int = 0


class ProjectRead(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    root_path: str | None = None
    created_at: datetime
    updated_at: datetime
    stats: ProjectStats = Field(default_factory=ProjectStats)

