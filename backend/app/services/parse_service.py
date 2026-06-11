from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.parsed_document import ParsedDocument
from app.models.source import Source
from app.parsers.registry import ParserRegistry
from app.services.operation_log_service import OperationLogService
from app.services.source_service import SourceService


class ParseService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.registry = ParserRegistry()
        self.logs = OperationLogService(db)

    def parse_source(self, source_id: str) -> ParsedDocument:
        source = SourceService(self.db).get_source(source_id)
        if source.status == "deleted":
            raise AppError(
                code="SOURCE_DELETED",
                message="资料已删除，不能解析",
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"source_id": source_id},
            )

        path = Path(source.storage_path)
        if not path.exists():
            raise AppError(
                code="SOURCE_FILE_MISSING",
                message="原始文件不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"storage_path": source.storage_path},
            )

        source.status = "parsing"
        self.db.flush()
        try:
            parsed = self.registry.parse(source.file_type, path, source.original_filename)
            self.db.execute(delete(ParsedDocument).where(ParsedDocument.source_id == source.id))
            document = ParsedDocument(
                project_id=source.project_id,
                source_id=source.id,
                title=parsed.title,
                text_content=parsed.text,
                markdown_content=parsed.markdown,
                metadata_={
                    **parsed.metadata,
                    "pages": [page.__dict__ for page in parsed.pages],
                    "tables": [table.__dict__ for table in parsed.tables],
                    "images": [image.__dict__ for image in parsed.images],
                },
                parser=parsed.parser,
            )
            source.status = "parsed"
            source.parser = parsed.parser
            source.error_message = None
            self.db.add(document)
            self.logs.record(
                action="source.parse",
                target_type="source",
                target_id=source.id,
                project_id=source.project_id,
                detail={"parser": parsed.parser, "text_length": len(parsed.text)},
            )
            self.db.commit()
            self.db.refresh(document)
            return document
        except Exception as exc:
            source.status = "failed"
            source.error_message = str(exc)
            self.db.commit()
            if isinstance(exc, AppError):
                raise
            raise AppError(
                code="PARSE_FAILED",
                message="资料解析失败",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"source_id": source.id, "error": str(exc)},
            ) from exc

    def get_parsed_document(self, source_id: str) -> ParsedDocument:
        SourceService(self.db).get_source(source_id)
        stmt = (
            select(ParsedDocument)
            .where(ParsedDocument.source_id == source_id)
            .order_by(ParsedDocument.created_at.desc())
            .limit(1)
        )
        document = self.db.scalars(stmt).first()
        if document is None:
            raise AppError(
                code="PARSED_DOCUMENT_NOT_FOUND",
                message="资料尚未解析",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"source_id": source_id},
            )
        return document

