from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.embedding import Embedding
from app.services.chunk_service import WikiChunk


class VectorStore:
    def __init__(self, db: Session) -> None:
        self.db = db

    def replace_page_embeddings(
        self,
        *,
        project_id: str,
        page_id: str,
        source_id: str | None,
        chunks: list[WikiChunk],
        vectors: list[list[float]],
    ) -> int:
        self.delete_page_embeddings(page_id)
        for chunk, vector in zip(chunks, vectors, strict=True):
            self.db.add(
                Embedding(
                    project_id=project_id,
                    page_id=page_id,
                    source_id=source_id,
                    chunk_index=chunk.chunk_index,
                    chunk_text=chunk.text,
                    embedding=vector,
                    chunk_metadata=chunk.metadata,
                )
            )
        self.db.flush()
        return len(chunks)

    def delete_page_embeddings(self, page_id: str) -> int:
        result = self.db.execute(delete(Embedding).where(Embedding.page_id == page_id))
        self.db.flush()
        return int(result.rowcount or 0)

    def delete_project_embeddings(self, project_id: str) -> int:
        result = self.db.execute(delete(Embedding).where(Embedding.project_id == project_id))
        self.db.flush()
        return int(result.rowcount or 0)

    def list_project_embeddings(self, project_id: str) -> list[Embedding]:
        stmt = (
            select(Embedding)
            .where(Embedding.project_id == project_id)
            .order_by(Embedding.page_id.asc(), Embedding.chunk_index.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_page_embeddings(self, page_id: str) -> list[Embedding]:
        stmt = select(Embedding).where(Embedding.page_id == page_id).order_by(Embedding.chunk_index)
        return list(self.db.scalars(stmt).all())
