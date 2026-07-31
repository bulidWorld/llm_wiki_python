import re
from pathlib import PurePosixPath

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import AppError
from app.models.parsed_document import ParsedDocument
from app.models.source import Source
from app.models.task import Task
from app.models.wiki_page import WikiPage
from app.schemas.wiki import WikiPageCreate, WikiPageUpdate
from app.services.operation_log_service import OperationLogService
from app.services.parse_service import ParseService
from app.services.project_service import ProjectService
from app.services.embedding_index_service import EmbeddingIndexService
from app.services.graph_builder import GraphBuilder
from app.services.task_service import TASK_TYPE_INGEST_WIKI_PAGE, TaskService
from app.utils.content_hash import sha256_text


class WikiService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.logs = OperationLogService(db)

    def list_pages(self, project_id: str) -> list[WikiPage]:
        ProjectService(self.db).get_project(project_id)
        stmt = select(WikiPage).where(WikiPage.project_id == project_id).order_by(WikiPage.path.asc())
        return list(self.db.scalars(stmt).all())

    def get_page(self, page_id: str) -> WikiPage:
        page = self.db.get(WikiPage, page_id)
        if page is None:
            raise AppError(
                code="WIKI_PAGE_NOT_FOUND",
                message="Wiki 页面不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"page_id": page_id},
            )
        return page

    def create_page(self, project_id: str, data: WikiPageCreate, created_by: str = "user") -> WikiPage:
        ProjectService(self.db).get_project(project_id)
        page = WikiPage(
            project_id=project_id,
            path=data.path,
            title=data.title,
            page_type=data.page_type,
            content_md=data.content_md,
            frontmatter=data.frontmatter or {},
            source_ids=data.source_ids,
            content_hash=sha256_text(data.content_md),
            created_by=created_by,
        )
        self.db.add(page)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                code="WIKI_PATH_EXISTS",
                message="Wiki 页面路径已存在",
                status_code=status.HTTP_409_CONFLICT,
                detail={"path": data.path},
            ) from exc

        self.logs.record(
            action="wiki.create",
            target_type="wiki_page",
            target_id=page.id,
            project_id=project_id,
            detail={"path": page.path, "page_type": page.page_type},
        )
        EmbeddingIndexService(self.db).rebuild_page(page.id, commit=False)
        GraphBuilder(self.db).rebuild_project(project_id, commit=False)
        self.db.commit()
        self.db.refresh(page)
        return page

    def create_page_ingest_task(self, page: WikiPage) -> Task:
        return TaskService(self.db).create_task(
            project_id=page.project_id,
            task_type=TASK_TYPE_INGEST_WIKI_PAGE,
            payload={
                "page_id": page.id,
                "current_stage": "pending",
                "timeline": wiki_ingest_timeline(),
            },
            message="等待摄入 Wiki 页面",
        )

    def create_page_without_ingest(
        self,
        project_id: str,
        data: WikiPageCreate,
        created_by: str = "user",
    ) -> WikiPage:
        ProjectService(self.db).get_project(project_id)
        page = WikiPage(
            project_id=project_id,
            path=data.path,
            title=data.title,
            page_type=data.page_type,
            content_md=data.content_md,
            frontmatter=data.frontmatter or {},
            source_ids=data.source_ids,
            content_hash=sha256_text(data.content_md),
            created_by=created_by,
        )
        self.db.add(page)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                code="WIKI_PATH_EXISTS",
                message="Wiki 页面路径已存在",
                status_code=status.HTTP_409_CONFLICT,
                detail={"path": data.path},
            ) from exc

        self.logs.record(
            action="wiki.create",
            target_type="wiki_page",
            target_id=page.id,
            project_id=project_id,
            detail={"path": page.path, "page_type": page.page_type, "ingest": "queued"},
        )
        self.db.commit()
        self.db.refresh(page)
        return page

    def create_page_and_create_ingest_task(
        self,
        project_id: str,
        data: WikiPageCreate,
        created_by: str = "user",
    ) -> tuple[WikiPage, Task]:
        page = self.create_page_without_ingest(project_id, data, created_by=created_by)
        task = self.create_page_ingest_task(page)
        return page, task

    def update_page(self, page_id: str, data: WikiPageUpdate) -> WikiPage:
        page = self.get_page(page_id)
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(page, key, value)
        if "content_md" in update_data and page.content_md is not None:
            page.content_hash = sha256_text(page.content_md)
        self.logs.record(
            action="wiki.update",
            target_type="wiki_page",
            target_id=page.id,
            project_id=page.project_id,
            detail={"fields": sorted(update_data.keys())},
        )
        try:
            if {"content_md", "path", "title", "page_type", "source_ids"} & set(update_data):
                EmbeddingIndexService(self.db).rebuild_page(page.id, commit=False)
                GraphBuilder(self.db).rebuild_project(page.project_id, commit=False)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                code="WIKI_PATH_EXISTS",
                message="Wiki 页面路径已存在",
                status_code=status.HTTP_409_CONFLICT,
                detail={"path": page.path},
            ) from exc
        self.db.refresh(page)
        return page

    def update_page_without_ingest(self, page_id: str, data: WikiPageUpdate) -> WikiPage:
        page = self.get_page(page_id)
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(page, key, value)
        if "content_md" in update_data and page.content_md is not None:
            page.content_hash = sha256_text(page.content_md)
            if isinstance(page.frontmatter, dict) and page.frontmatter.get("summary"):
                frontmatter = dict(page.frontmatter)
                frontmatter.pop("summary", None)
                frontmatter.pop("summary_source", None)
                frontmatter.pop("summary_updated_at", None)
                page.frontmatter = frontmatter
        self.logs.record(
            action="wiki.update",
            target_type="wiki_page",
            target_id=page.id,
            project_id=page.project_id,
            detail={"fields": sorted(update_data.keys()), "ingest": "queued"},
        )
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                code="WIKI_PATH_EXISTS",
                message="Wiki 页面路径已存在",
                status_code=status.HTTP_409_CONFLICT,
                detail={"path": page.path},
            ) from exc
        self.db.refresh(page)
        return page

    def update_page_and_create_ingest_task(self, page_id: str, data: WikiPageUpdate) -> tuple[WikiPage, Task]:
        page = self.update_page_without_ingest(page_id, data)
        task = self.create_page_ingest_task(page)
        return page, task

    def delete_page(self, page_id: str) -> WikiPage:
        page = self.get_page(page_id)
        self.logs.record(
            action="wiki.delete",
            target_type="wiki_page",
            target_id=page.id,
            project_id=page.project_id,
            detail={"path": page.path},
        )
        EmbeddingIndexService(self.db).delete_page(page.id, commit=False)
        self.db.delete(page)
        self.db.flush()
        GraphBuilder(self.db).rebuild_project(page.project_id, commit=False)
        self.db.commit()
        return page

    def generate_source_page(self, source_id: str) -> WikiPage:
        parsed_document = ParseService(self.db).get_parsed_document(source_id)
        source = self.db.get(Source, source_id)
        if source is None:
            raise AppError(
                code="SOURCE_NOT_FOUND",
                message="资料不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"source_id": source_id},
            )

        path = self._unique_source_path(source)
        title = parsed_document.title or source.original_filename
        content = build_source_page_content(source, parsed_document)
        page = WikiPage(
            project_id=source.project_id,
            path=path,
            title=title,
            page_type="source",
            content_md=content,
            frontmatter={
                "type": "source",
                "title": title,
                "sources": [{"source_id": source.id}],
                "confidence": "medium",
                "created_by": "template",
            },
            source_ids=[source.id],
            content_hash=sha256_text(content),
            created_by="template",
        )
        self.db.add(page)
        self.logs.record(
            action="wiki.generate_source",
            target_type="source",
            target_id=source.id,
            project_id=source.project_id,
            detail={"path": path},
        )
        self.db.flush()
        EmbeddingIndexService(self.db).rebuild_page(page.id, commit=False)
        GraphBuilder(self.db).rebuild_project(source.project_id, commit=False)
        self.db.commit()
        self.db.refresh(page)
        source.status = "done"
        self.db.commit()
        self.db.refresh(page)
        return page

    def count_pages(self, project_id: str) -> int:
        return self.db.scalar(
            select(func.count()).select_from(WikiPage).where(WikiPage.project_id == project_id)
        ) or 0

    def _unique_source_path(self, source: Source) -> str:
        base = slugify(PurePosixPath(source.original_filename).stem) or "source"
        candidate = f"wiki/sources/{base}.md"
        counter = 2
        while self.db.scalar(
            select(func.count())
            .select_from(WikiPage)
            .where(WikiPage.project_id == source.project_id, WikiPage.path == candidate)
        ):
            candidate = f"wiki/sources/{base}-{counter}.md"
            counter += 1
        return candidate


def build_source_page_content(source: Source, parsed_document: ParsedDocument) -> str:
    excerpt = parsed_document.markdown_content.strip()
    if len(excerpt) > 6000:
        excerpt = f"{excerpt[:6000].rstrip()}\n\n..."
    return "\n\n".join(
        [
            f"# {parsed_document.title or source.original_filename}",
            "## 来源",
            f"- 文件名：{source.original_filename}",
            f"- Source ID：{source.id}",
            f"- SHA256：{source.sha256}",
            "## 摘要",
            parsed_document.text_content.strip()[:1000] or "暂无可解析文本。",
            "## 解析内容",
            excerpt or "暂无可解析内容。",
        ]
    )


def slugify(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", value.strip()).strip("-")
    return normalized.lower()


def wiki_ingest_timeline() -> list[dict]:
    return [
        {"id": "load_page", "label": "读取页面", "status": "pending", "message": "等待读取 Wiki 页面"},
        {"id": "summarize", "label": "页面摘要", "status": "pending", "message": "等待生成摘要"},
        {"id": "save_metadata", "label": "保存元信息", "status": "pending", "message": "等待保存摘要元信息"},
        {"id": "create_version", "label": "版本记录", "status": "pending", "message": "等待记录页面版本"},
        {"id": "quality_check", "label": "质量检查", "status": "pending", "message": "等待检查页面质量"},
        {"id": "build_embeddings", "label": "语义索引", "status": "pending", "message": "等待重建 embedding"},
        {"id": "rebuild_graph", "label": "知识图谱", "status": "pending", "message": "等待重建图谱"},
    ]
