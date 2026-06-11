from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.schemas.search import SearchResult
from app.services.search_service import SearchService


MAX_CONTEXT_CHARS = 5000


@dataclass(frozen=True)
class ContextItem:
    page_id: str
    source_id: str | None
    title: str
    path: str
    quote: str
    score: float
    page_type: str


class ContextBuilder:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.search = SearchService(db)

    def build(self, project_id: str, question: str, *, limit: int) -> list[ContextItem]:
        search_results = self.search.search(
            project_id,
            query=question,
            mode="hybrid",
            limit=limit,
        )
        items: list[ContextItem] = []
        used_chars = 0
        seen_pages: set[str] = set()
        for result in search_results:
            if result.page_id in seen_pages:
                continue
            quote = trim_quote(result.snippet)
            if not quote:
                continue
            if used_chars + len(quote) > MAX_CONTEXT_CHARS:
                quote = quote[: max(MAX_CONTEXT_CHARS - used_chars, 0)].rstrip()
            if not quote:
                break
            items.append(to_context_item(result, quote))
            seen_pages.add(result.page_id)
            used_chars += len(quote)
            if used_chars >= MAX_CONTEXT_CHARS:
                break
        return items


def to_context_item(result: SearchResult, quote: str) -> ContextItem:
    return ContextItem(
        page_id=result.page_id,
        source_id=None,
        title=result.title,
        path=result.path,
        quote=quote,
        score=result.score,
        page_type=result.page_type,
    )


def trim_quote(value: str, *, max_chars: int = 600) -> str:
    compact = " ".join(value.split())
    if len(compact) <= max_chars:
        return compact
    return f"{compact[:max_chars].rstrip()}..."
