from typing import Literal

from pydantic import BaseModel, Field


SearchMode = Literal["keyword", "vector", "hybrid"]


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    mode: SearchMode = "hybrid"
    limit: int = Field(default=10, ge=1, le=50)


class SearchResult(BaseModel):
    type: str = "wiki_page"
    page_id: str
    title: str
    path: str
    snippet: str
    score: float
    page_type: str
    chunk_index: int | None = None


class SearchResponse(BaseModel):
    results: list[SearchResult]
