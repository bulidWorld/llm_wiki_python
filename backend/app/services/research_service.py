from collections.abc import Callable
from dataclasses import asdict
from urllib.parse import urlparse
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.models.research_task import ResearchTask
from app.models.review_item import ReviewItem
from app.models.source import Source
from app.schemas.research import ResearchTaskCreate
from app.schemas.review import ReviewItemCreate
from app.services.content_extractor import ContentExtractor, ExtractedContent
from app.services.file_storage import FileStorage
from app.services.operation_log_service import OperationLogService
from app.services.parse_service import ParseService
from app.services.project_service import ProjectService
from app.services.review_service import ReviewService
from app.services.task_service import (
    TASK_STATUS_FAILED,
    TASK_STATUS_PENDING,
    TASK_STATUS_RUNNING,
    TASK_STATUS_SUCCESS,
)
from app.services.web_fetcher import WebFetcher
from app.services.web_search_provider import WebSearchProvider, WebSearchResult
from app.utils.hash import new_sha256


class ResearchService:
    def __init__(
        self,
        db: Session,
        *,
        settings: Settings | None = None,
        search_provider: WebSearchProvider | None = None,
        web_fetcher: WebFetcher | None = None,
        content_extractor: ContentExtractor | None = None,
    ) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.storage = FileStorage(self.settings.storage_root)
        self.logs = OperationLogService(db)
        self.search_provider = search_provider or WebSearchProvider(self.settings)
        self.web_fetcher = web_fetcher or WebFetcher(self.settings)
        self.content_extractor = content_extractor or ContentExtractor()

    def create_task(self, project_id: str, data: ResearchTaskCreate) -> ResearchTask:
        ProjectService(self.db).get_project(project_id)
        task = ResearchTask(
            project_id=project_id,
            title=data.title.strip(),
            query=data.query.strip(),
            status=TASK_STATUS_PENDING,
            result={},
        )
        self.db.add(task)
        self.db.flush()
        self.logs.record(
            action="research.create",
            target_type="research_task",
            target_id=task.id,
            project_id=project_id,
            detail={"title": task.title},
        )
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_tasks(self, project_id: str) -> list[ResearchTask]:
        ProjectService(self.db).get_project(project_id)
        stmt = (
            select(ResearchTask)
            .where(ResearchTask.project_id == project_id)
            .order_by(ResearchTask.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_task(self, research_task_id: str) -> ResearchTask:
        task = self.db.get(ResearchTask, research_task_id)
        if task is None:
            raise AppError(
                code="RESEARCH_TASK_NOT_FOUND",
                message="研究任务不存在",
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"research_task_id": research_task_id},
            )
        return task

    def attach_worker_task(self, research_task_id: str, task_id: str) -> ResearchTask:
        research_task = self.get_task(research_task_id)
        research_task.task_id = task_id
        research_task.status = TASK_STATUS_PENDING
        self.db.commit()
        self.db.refresh(research_task)
        return research_task

    def run_task(
        self,
        research_task_id: str,
        progress: Callable[[int, str], None] | None = None,
    ) -> dict:
        research_task = self.get_task(research_task_id)
        research_task.status = TASK_STATUS_RUNNING
        research_task.error_message = None
        research_task.result = {
            "query": research_task.query,
            "search_results": [],
            "fetched": [],
            "failed": [],
        }
        self.db.commit()
        self._progress(progress, 10, "生成搜索候选")

        results = self.search_provider.search(
            research_task.query,
            limit=self.settings.research_max_results,
        )
        if not results:
            error = "没有可用搜索结果。可在 query 中直接提供 URL，或配置 RESEARCH_SEARCH_API_URL。"
            self._mark_failed(research_task, error, {"query": research_task.query})
            raise AppError(
                code="RESEARCH_NO_RESULTS",
                message=error,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        research_task.result = {
            **(research_task.result or {}),
            "search_results": [asdict(result) for result in results],
        }
        self.db.commit()

        fetched: list[dict] = []
        failed: list[dict] = []
        for index, result in enumerate(results):
            self._progress(
                progress,
                20 + int(50 * index / max(len(results), 1)),
                f"抓取网页 {index + 1}/{len(results)}",
            )
            try:
                item = self._fetch_and_store(research_task, result)
                fetched.append(item)
            except Exception as exc:
                failed.append({"url": result.url, "title": result.title, "error": str(exc)})
            research_task.result = {
                **(research_task.result or {}),
                "fetched": fetched,
                "failed": failed,
            }
            self.db.commit()

        if not fetched:
            error = "候选网页均抓取失败"
            self._mark_failed(research_task, error, {"failed": failed})
            raise AppError(
                code="RESEARCH_FETCH_FAILED",
                message=error,
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"failed": failed},
            )

        self._progress(progress, 85, "生成研究审核项")
        review_item = self._create_review_item(research_task, fetched, failed)
        result = {
            **(research_task.result or {}),
            "review_item_id": review_item.id,
            "source_ids": [item["source_id"] for item in fetched],
        }
        research_task.status = TASK_STATUS_SUCCESS
        research_task.result = result
        research_task.error_message = None
        self.logs.record(
            action="research.success",
            target_type="research_task",
            target_id=research_task.id,
            project_id=research_task.project_id,
            detail={
                "sources_created": len(fetched),
                "failed": len(failed),
                "review_item_id": review_item.id,
            },
        )
        self.db.commit()
        self.db.refresh(research_task)
        self._progress(progress, 95, "研究结果已保存")
        return result

    def _fetch_and_store(self, research_task: ResearchTask, result: WebSearchResult) -> dict:
        fetched = self.web_fetcher.fetch(result.url)
        extracted = self.content_extractor.extract(fetched.html, fetched.final_url)
        if not extracted.text.strip():
            raise ValueError("网页正文为空")

        source = self._create_external_source(research_task.project_id, result, extracted)
        document = ParseService(self.db).parse_source(source.id)
        return {
            "title": extracted.title,
            "url": result.url,
            "final_url": fetched.final_url,
            "source_id": source.id,
            "parsed_document_id": document.id,
            "text_length": len(extracted.text),
            "metadata": extracted.metadata,
        }

    def _create_external_source(
        self,
        project_id: str,
        result: WebSearchResult,
        extracted: ExtractedContent,
    ) -> Source:
        source_id = str(uuid4())
        filename = f"{source_id}.html"
        storage_path = self.storage.raw_source_path(project_id, source_id, ".html")
        self.storage.ensure_parent(storage_path)
        storage_path.write_text(extracted.html, encoding="utf-8")

        digest = new_sha256()
        content = storage_path.read_bytes()
        digest.update(content)

        source = Source(
            id=source_id,
            project_id=project_id,
            filename=filename,
            original_filename=self._external_filename(extracted.title, result.url),
            file_type="html",
            mime_type="text/html",
            storage_path=str(storage_path),
            sha256=digest.hexdigest(),
            size_bytes=len(content),
            status="uploaded",
        )
        self.db.add(source)
        self.db.flush()
        self.logs.record(
            action="source.external_create",
            target_type="source",
            target_id=source.id,
            project_id=project_id,
            detail={
                "url": result.url,
                "title": extracted.title,
                "origin": "deep_research",
            },
        )
        self.db.commit()
        self.db.refresh(source)
        return source

    def _create_review_item(
        self,
        research_task: ResearchTask,
        fetched: list[dict],
        failed: list[dict],
    ) -> ReviewItem:
        description_lines = [
            f"Deep Research 已为「{research_task.title}」抓取 {len(fetched)} 条外部资料。",
        ]
        if failed:
            description_lines.append(f"{len(failed)} 条候选网页抓取失败，详情见 suggestion.failed。")
        return ReviewService(self.db).create_item(
            research_task.project_id,
            ReviewItemCreate(
                item_type="knowledge_gap",
                title=f"研究结果待审核：{research_task.title}",
                description="\n".join(description_lines),
                severity="medium",
                source_id=fetched[0]["source_id"] if fetched else None,
                suggestion={
                    "origin": "deep_research",
                    "research_task_id": research_task.id,
                    "query": research_task.query,
                    "sources": fetched,
                    "failed": failed,
                },
            ),
        )

    def _mark_failed(self, research_task: ResearchTask, error: str, detail: dict | None = None) -> None:
        research_task.status = TASK_STATUS_FAILED
        research_task.error_message = error
        research_task.result = {**(research_task.result or {}), **(detail or {})}
        self.logs.record(
            action="research.failed",
            target_type="research_task",
            target_id=research_task.id,
            project_id=research_task.project_id,
            detail={"error_message": error},
        )
        self.db.commit()

    def _external_filename(self, title: str, url: str) -> str:
        host = urlparse(url).netloc or "external"
        safe_title = "".join(char if char.isalnum() or char in "-_ " else "-" for char in title)
        safe_title = "-".join(safe_title.split())[:80] or "external-source"
        safe_host = host.replace(":", "-")
        return f"{safe_host}-{safe_title}.html"

    def _progress(
        self,
        progress: Callable[[int, str], None] | None,
        value: int,
        message: str,
    ) -> None:
        if progress:
            progress(value, message)
