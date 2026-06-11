from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    filename: str
    original_filename: str
    file_type: str
    mime_type: str | None
    storage_path: str
    sha256: str
    size_bytes: int
    status: str
    parser: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class SourceUploadResponse(SourceRead):
    duplicate_source_id: str | None = None

