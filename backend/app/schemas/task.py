from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    source_id: str | None
    task_type: str
    status: str
    progress: int
    message: str | None
    payload: dict | None
    result: dict | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class TaskCreate(BaseModel):
    project_id: str
    source_id: str | None = None
    task_type: str = Field(min_length=1, max_length=100)
    payload: dict | None = None


class TaskListQuery(BaseModel):
    source_id: str | None = None
    limit: int = Field(default=50, ge=1, le=200)
