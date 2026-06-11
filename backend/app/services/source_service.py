from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.models.source import Source
from app.services.file_storage import FileStorage
from app.services.operation_log_service import OperationLogService
from app.services.project_service import ProjectService
from app.utils.hash import new_sha256


class UploadedSourceResult:
    def __init__(self, source: Source, duplicate_source_id: str | None) -> None:
        self.source = source
        self.duplicate_source_id = duplicate_source_id


class SourceService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.storage = FileStorage(self.settings.storage_root)
        self.logs = OperationLogService(db)

    def list_sources(self, project_id: str) -> list[Source]:
        ProjectService(self.db).get_project(project_id)
        stmt = (
            select(Source)
            .where(Source.project_id == project_id, Source.status != "deleted")
            .order_by(Source.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_source(self, source_id: str) -> Source:
        source = self.db.get(Source, source_id)
        if source is None:
            raise AppError(
                code="SOURCE_NOT_FOUND",
                message="资料不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"source_id": source_id},
            )
        return source

    async def upload_source(self, project_id: str, upload: UploadFile) -> UploadedSourceResult:
        ProjectService(self.db).get_project(project_id)
        original_filename = upload.filename or "uploaded-file"
        extension = Path(original_filename).suffix.lower()
        self._validate_extension(extension)

        source_id = str(uuid4())
        storage_path = self.storage.raw_source_path(project_id, source_id, extension)
        self.storage.ensure_parent(storage_path)

        digest = new_sha256()
        size_bytes = 0
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024

        try:
            with storage_path.open("wb") as target:
                while chunk := await upload.read(1024 * 1024):
                    size_bytes += len(chunk)
                    if size_bytes > max_bytes:
                        raise AppError(
                            code="FILE_TOO_LARGE",
                            message="文件超过上传大小限制",
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail={"max_upload_size_mb": self.settings.max_upload_size_mb},
                        )
                    digest.update(chunk)
                    target.write(chunk)
        except Exception:
            if storage_path.exists():
                storage_path.unlink()
            raise
        finally:
            await upload.close()

        if size_bytes == 0:
            storage_path.unlink(missing_ok=True)
            raise AppError(
                code="EMPTY_FILE",
                message="上传文件不能为空",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        sha256 = digest.hexdigest()
        duplicate = self._find_duplicate(project_id, sha256)
        source = Source(
            id=source_id,
            project_id=project_id,
            filename=storage_path.name,
            original_filename=original_filename,
            file_type=extension.lstrip("."),
            mime_type=upload.content_type,
            storage_path=str(storage_path),
            sha256=sha256,
            size_bytes=size_bytes,
            status="uploaded",
        )
        self.db.add(source)
        self.db.flush()
        self.logs.record(
            action="source.upload",
            target_type="source",
            target_id=source.id,
            project_id=project_id,
            detail={
                "original_filename": original_filename,
                "size_bytes": size_bytes,
                "sha256": sha256,
                "duplicate_source_id": duplicate.id if duplicate else None,
            },
        )
        self.db.commit()
        self.db.refresh(source)
        return UploadedSourceResult(source, duplicate.id if duplicate else None)

    def delete_source(self, source_id: str) -> Source:
        source = self.get_source(source_id)
        source.status = "deleted"
        self.logs.record(
            action="source.delete",
            target_type="source",
            target_id=source.id,
            project_id=source.project_id,
            detail={"original_filename": source.original_filename},
        )
        self.db.commit()
        self.db.refresh(source)
        return source

    def _validate_extension(self, extension: str) -> None:
        if not extension or extension not in self.settings.allowed_file_type_list:
            raise AppError(
                code="UNSUPPORTED_FILE_TYPE",
                message="不支持的文件类型",
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"allowed_file_types": self.settings.allowed_file_type_list},
            )

    def _find_duplicate(self, project_id: str, sha256: str) -> Source | None:
        stmt = (
            select(Source)
            .where(
                Source.project_id == project_id,
                Source.sha256 == sha256,
                Source.status != "deleted",
            )
            .order_by(Source.created_at.asc())
            .limit(1)
        )
        return self.db.scalars(stmt).first()

