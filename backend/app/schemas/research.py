from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResearchTaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    query: str = Field(min_length=1)


class ResearchTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    task_id: str | None
    title: str
    query: str
    status: str
    result: dict | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
