from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ParsedDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    source_id: str
    title: str | None
    text_content: str
    markdown_content: str
    metadata_: dict | None = Field(serialization_alias="metadata")
    parser: str | None
    created_at: datetime
    updated_at: datetime

