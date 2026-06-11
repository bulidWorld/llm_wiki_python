from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.wiki_page import WikiPage
from app.services.chunk_service import ChunkService
from app.services.embedding_service import EmbeddingService
from app.services.project_service import ProjectService
from app.services.vector_store import VectorStore


class EmbeddingIndexService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.chunks = ChunkService()
        self.embeddings = EmbeddingService()
        self.store = VectorStore(db)

    def rebuild_page(self, page_id: str, *, commit: bool = True) -> int:
        page = self.db.get(WikiPage, page_id)
        if page is None:
            raise AppError(
                code="WIKI_PAGE_NOT_FOUND",
                message="Wiki 页面不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"page_id": page_id},
            )

        chunks = self.chunks.chunk_page(page)
        source_id = (page.source_ids or [None])[0]
        vectors = self.embeddings.embed_texts([chunk.text for chunk in chunks])
        count = self.store.replace_page_embeddings(
            project_id=page.project_id,
            page_id=page.id,
            source_id=source_id,
            chunks=chunks,
            vectors=vectors,
        )
        if commit:
            self.db.commit()
        return count

    def delete_page(self, page_id: str, *, commit: bool = True) -> int:
        count = self.store.delete_page_embeddings(page_id)
        if commit:
            self.db.commit()
        return count

    def rebuild_project(self, project_id: str, *, commit: bool = True) -> tuple[int, int]:
        ProjectService(self.db).get_project(project_id)
        self.store.delete_project_embeddings(project_id)
        pages = list(
            self.db.scalars(
                select(WikiPage).where(WikiPage.project_id == project_id).order_by(WikiPage.path)
            ).all()
        )
        chunks_indexed = 0
        pages_indexed = 0
        for page in pages:
            chunks = self.chunks.chunk_page(page)
            if not chunks:
                continue
            vectors = self.embeddings.embed_texts([chunk.text for chunk in chunks])
            source_id = (page.source_ids or [None])[0]
            chunks_indexed += self.store.replace_page_embeddings(
                project_id=page.project_id,
                page_id=page.id,
                source_id=source_id,
                chunks=chunks,
                vectors=vectors,
            )
            pages_indexed += 1

        if commit:
            self.db.commit()
        return chunks_indexed, pages_indexed
