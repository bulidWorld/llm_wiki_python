from dataclasses import dataclass
import math
import re

from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.embedding import Embedding
from app.models.wiki_page import WikiPage
from app.schemas.search import SearchResult
from app.services.embedding_service import EmbeddingService, tokenize
from app.services.project_service import ProjectService
from app.services.vector_store import VectorStore


@dataclass
class RankedResult:
    page: WikiPage
    score: float
    snippet: str
    chunk_index: int | None = None


class SearchService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore(db)

    def search(self, project_id: str, *, query: str, mode: str, limit: int) -> list[SearchResult]:
        ProjectService(self.db).get_project(project_id)
        clean_query = query.strip()
        if not clean_query:
            raise AppError(
                code="EMPTY_SEARCH_QUERY",
                message="搜索关键词不能为空",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if mode == "keyword":
            ranked = self.keyword_search(project_id, clean_query, limit)
        elif mode == "vector":
            ranked = self.vector_search(project_id, clean_query, limit)
        elif mode == "hybrid":
            ranked = self.hybrid_search(project_id, clean_query, limit)
        else:
            raise AppError(
                code="UNSUPPORTED_SEARCH_MODE",
                message="不支持的搜索模式",
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"mode": mode},
            )

        return [
            SearchResult(
                page_id=item.page.id,
                title=item.page.title,
                path=item.page.path,
                snippet=item.snippet,
                score=round(item.score, 6),
                page_type=item.page.page_type,
                chunk_index=item.chunk_index,
            )
            for item in ranked[:limit]
        ]

    def keyword_search(self, project_id: str, query: str, limit: int) -> list[RankedResult]:
        terms = tokenize(query)
        if not terms:
            terms = [query.lower()]
        pages = self._list_pages(project_id)
        ranked: list[RankedResult] = []
        for page in pages:
            searchable = f"{page.title}\n{page.path}\n{page.content_md}".lower()
            score = sum(searchable.count(term) for term in terms)
            if query.lower() in searchable:
                score += 2
            if score <= 0:
                continue
            ranked.append(
                RankedResult(
                    page=page,
                    score=float(score),
                    snippet=make_snippet(page.content_md, query, terms),
                )
            )
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[:limit]

    def vector_search(self, project_id: str, query: str, limit: int) -> list[RankedResult]:
        query_vector = self.embedding_service.embed_text(query)
        embeddings = self.vector_store.list_project_embeddings(project_id)
        page_ids = {embedding.page_id for embedding in embeddings}
        pages = self._pages_by_id(page_ids)
        ranked: list[RankedResult] = []
        for embedding in embeddings:
            page = pages.get(embedding.page_id)
            if page is None:
                continue
            score = cosine_similarity(query_vector, embedding.embedding)
            if score <= 0:
                continue
            ranked.append(
                RankedResult(
                    page=page,
                    score=score,
                    snippet=make_snippet(embedding.chunk_text, query, tokenize(query)),
                    chunk_index=embedding.chunk_index,
                )
            )
        ranked.sort(key=lambda item: item.score, reverse=True)
        return dedupe_by_page(ranked)[:limit]

    def hybrid_search(self, project_id: str, query: str, limit: int) -> list[RankedResult]:
        keyword_results = self.keyword_search(project_id, query, limit * 2)
        vector_results = self.vector_search(project_id, query, limit * 2)
        merged: dict[str, RankedResult] = {}

        for index, item in enumerate(keyword_results):
            normalized = 1.0 / (index + 1)
            merged[item.page.id] = RankedResult(
                page=item.page,
                score=normalized * 0.55,
                snippet=item.snippet,
                chunk_index=item.chunk_index,
            )

        for index, item in enumerate(vector_results):
            normalized = 1.0 / (index + 1)
            existing = merged.get(item.page.id)
            if existing is None:
                merged[item.page.id] = RankedResult(
                    page=item.page,
                    score=normalized * 0.45,
                    snippet=item.snippet,
                    chunk_index=item.chunk_index,
                )
            else:
                existing.score += normalized * 0.45
                if item.chunk_index is not None:
                    existing.snippet = item.snippet
                    existing.chunk_index = item.chunk_index

        ranked = list(merged.values())
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[:limit]

    def _list_pages(self, project_id: str) -> list[WikiPage]:
        stmt = select(WikiPage).where(WikiPage.project_id == project_id)
        return list(self.db.scalars(stmt).all())

    def _pages_by_id(self, page_ids: set[str]) -> dict[str, WikiPage]:
        if not page_ids:
            return {}
        stmt = select(WikiPage).where(WikiPage.id.in_(page_ids))
        return {page.id: page for page in self.db.scalars(stmt).all()}


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return numerator / (left_norm * right_norm)


def dedupe_by_page(results: list[RankedResult]) -> list[RankedResult]:
    seen: set[str] = set()
    deduped: list[RankedResult] = []
    for result in results:
        if result.page.id in seen:
            continue
        seen.add(result.page.id)
        deduped.append(result)
    return deduped


def make_snippet(text: str, query: str, terms: list[str], *, window: int = 180) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if not compact:
        return ""
    lower = compact.lower()
    positions = [lower.find(term.lower()) for term in [query, *terms] if term]
    positions = [position for position in positions if position >= 0]
    center = min(positions) if positions else 0
    start = max(center - window // 2, 0)
    end = min(start + window, len(compact))
    snippet = compact[start:end].strip()
    if start > 0:
        snippet = f"...{snippet}"
    if end < len(compact):
        snippet = f"{snippet}..."
    return snippet
