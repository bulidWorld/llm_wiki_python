from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EmbeddingChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    page_id: str
    source_id: str | None
    chunk_index: int
    chunk_text: str
    chunk_metadata: dict | None
    created_at: datetime


class EmbeddingRebuildResult(BaseModel):
    project_id: str
    page_id: str | None = None
    chunks_indexed: int
    pages_indexed: int
